from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
import secrets
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import (
    Depends,
    FastAPI,
    File,
    Form,
    Header,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pypdf import PdfReader

from . import __version__
from .api import (
    audit_bytes,
    audit_governance_bytes,
    audit_revisability_bytes,
)
from .change_monitor import monitor_request_documents
from .change_monitor_models import ChangeMonitorRequest
from .evidence_pack import audit_evidence_pack_zip
from .exit_assurance import audit_exit_zip
from .ingest import SUPPORTED_EXTENSIONS
from .report import report_to_dict
from .rules import get_weight_preset
from .suite_models import (
    PLAN_LIMITS as SUITE_PLAN_LIMITS,
)
from .suite_models import (
    plan_allows_mode,
    suite_capabilities,
)

PLAN_LIMITS = dict(SUITE_PLAN_LIMITS)
MAX_ALLOWED_UPLOAD_BYTES = 50 * 1024 * 1024
MAX_EVIDENCE_PACK_BYTES = 100 * 1024 * 1024
DEFAULT_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_PDF_PAGES = 300
REFUND_WINDOW_DAYS = 14
REFUND_MAX_JOBS = 2


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _period_key() -> str:
    return datetime.now(UTC).strftime("%Y-%m")


def _hash_api_key(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ServiceSettings:
    data_dir: Path
    max_workers: int = 2
    report_retention_days: int = 7
    billing_webhook_secret: str | None = None
    stripe_webhook_secret: str | None = None
    admin_token: str | None = None
    inline_worker: bool = False

    @classmethod
    def from_env(cls) -> ServiceSettings:
        data_dir = Path(
            os.environ.get("ESG_SERVICE_DATA_DIR", ".esg-commitment-audit-service")
        )
        return cls(
            data_dir=data_dir,
            max_workers=max(1, int(os.environ.get("ESG_SERVICE_MAX_WORKERS", "2"))),
            report_retention_days=max(
                1, int(os.environ.get("ESG_REPORT_RETENTION_DAYS", "7"))
            ),
            billing_webhook_secret=os.environ.get("ESG_BILLING_WEBHOOK_SECRET"),
            stripe_webhook_secret=os.environ.get("ESG_STRIPE_WEBHOOK_SECRET"),
            admin_token=os.environ.get("ESG_ADMIN_TOKEN"),
            inline_worker=os.environ.get("ESG_INLINE_WORKER", "").lower()
            in {"1", "true", "yes"},
        )


class CommercialStore:
    def __init__(self, data_dir: Path, report_retention_days: int = 7) -> None:
        self.data_dir = data_dir
        self.report_retention_days = report_retention_days
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "service.sqlite3"
        self.input_dir = self.data_dir / "inputs"
        self.report_dir = self.data_dir / "reports"
        self.input_dir.mkdir(parents=True, exist_ok=True)
        self.report_dir.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS organizations (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    plan TEXT NOT NULL,
                    monthly_document_limit INTEGER NOT NULL,
                    documents_used INTEGER NOT NULL DEFAULT 0,
                    usage_period TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    billing_started_at TEXT,
                    billing_status TEXT
                );
                CREATE TABLE IF NOT EXISTS api_keys (
                    id TEXT PRIMARY KEY,
                    organization_id TEXT NOT NULL REFERENCES organizations(id),
                    name TEXT NOT NULL,
                    key_hash TEXT NOT NULL UNIQUE,
                    prefix TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    revoked_at TEXT
                );
                CREATE TABLE IF NOT EXISTS audit_jobs (
                    id TEXT PRIMARY KEY,
                    organization_id TEXT NOT NULL REFERENCES organizations(id),
                    status TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    extension TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    byte_count INTEGER NOT NULL,
                    weights TEXT NOT NULL,
                    audit_mode TEXT NOT NULL DEFAULT 'commitment',
                    audit_profile TEXT NOT NULL DEFAULT 'general',
                    audit_scope TEXT NOT NULL DEFAULT 'single_system',
                    input_path TEXT NOT NULL,
                    report_path TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    completed_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_audit_jobs_org
                    ON audit_jobs(organization_id, created_at);
                """
            )
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(organizations)")
            }
            if "billing_started_at" not in columns:
                connection.execute(
                    "ALTER TABLE organizations ADD COLUMN billing_started_at TEXT"
                )
            if "billing_status" not in columns:
                connection.execute(
                    "ALTER TABLE organizations ADD COLUMN billing_status TEXT"
                )
            job_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(audit_jobs)")
            }
            if "audit_mode" not in job_columns:
                connection.execute(
                    "ALTER TABLE audit_jobs ADD COLUMN audit_mode TEXT "
                    "NOT NULL DEFAULT 'commitment'"
                )
            if "audit_profile" not in job_columns:
                connection.execute(
                    "ALTER TABLE audit_jobs ADD COLUMN audit_profile TEXT "
                    "NOT NULL DEFAULT 'general'"
                )
            if "audit_scope" not in job_columns:
                connection.execute(
                    "ALTER TABLE audit_jobs ADD COLUMN audit_scope TEXT "
                    "NOT NULL DEFAULT 'single_system'"
                )

    def create_organization(
        self,
        name: str,
        plan: str = "trial",
        monthly_document_limit: int | None = None,
    ) -> str:
        if plan not in PLAN_LIMITS:
            raise ValueError(f"Unknown plan '{plan}'")
        organization_id = f"org_{uuid4().hex}"
        limit = monthly_document_limit or PLAN_LIMITS[plan]
        if not 1 <= limit <= 1_000_000:
            raise ValueError("Monthly document limit must be between 1 and 1,000,000")
        created_at = _utc_now()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO organizations
                    (id, name, plan, monthly_document_limit, documents_used,
                     usage_period, active, created_at, billing_started_at)
                VALUES (?, ?, ?, ?, 0, ?, 1, ?, ?)
                """,
                (
                    organization_id,
                    name,
                    plan,
                    limit,
                    _period_key(),
                    created_at,
                    created_at if plan != "trial" else None,
                ),
            )
        return organization_id

    def create_api_key(self, organization_id: str, name: str) -> str:
        _, token = self.create_api_key_record(organization_id, name)
        return token

    def create_api_key_record(
        self,
        organization_id: str,
        name: str,
    ) -> tuple[str, str]:
        key_id = f"key_{uuid4().hex}"
        with self._connect() as connection:
            organization = connection.execute(
                "SELECT active, plan FROM organizations WHERE id = ?",
                (organization_id,),
            ).fetchone()
            if organization is None:
                raise ValueError("Organization not found")
            if not organization["active"]:
                raise ValueError("Organization is inactive")
            token_prefix = (
                "ai_live_"
                if str(organization["plan"]).startswith("ai-")
                else "esg_live_"
            )
            token = f"{token_prefix}{secrets.token_urlsafe(32)}"
            prefix = token[:16]
            connection.execute(
                """
                INSERT INTO api_keys
                    (id, organization_id, name, key_hash, prefix, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    key_id,
                    organization_id,
                    name,
                    _hash_api_key(token),
                    prefix,
                    _utc_now(),
                ),
            )
        return key_id, token

    def revoke_api_key(self, key_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE api_keys
                SET revoked_at = ?
                WHERE id = ? AND revoked_at IS NULL
                """,
                (_utc_now(), key_id),
            )
        return cursor.rowcount == 1

    def list_api_keys(self, organization_id: str) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, name, prefix, created_at, revoked_at
                FROM api_keys
                WHERE organization_id = ?
                ORDER BY created_at
                """,
                (organization_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def set_plan(
        self,
        organization_id: str,
        plan: str,
        *,
        active: bool = True,
        billing_status: str = "active",
    ) -> None:
        if plan not in PLAN_LIMITS:
            raise ValueError(f"Unknown plan '{plan}'")
        with self._connect() as connection:
            started_at = _utc_now()
            cursor = connection.execute(
                """
                UPDATE organizations
                SET plan = ?, monthly_document_limit = ?, active = ?,
                    billing_status = ?,
                    billing_started_at = CASE
                      WHEN billing_started_at IS NULL AND ? != 'trial' THEN ?
                      ELSE billing_started_at
                    END
                WHERE id = ?
                """,
                (
                    plan,
                    PLAN_LIMITS[plan],
                    int(active),
                    billing_status,
                    plan,
                    started_at,
                    organization_id,
                ),
            )
            if cursor.rowcount != 1:
                raise ValueError("Organization not found")

    def deactivate_organization(
        self,
        organization_id: str,
        *,
        billing_status: str = "manually_deactivated",
    ) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE organizations SET active = 0, billing_status = ? WHERE id = ?",
                (billing_status, organization_id),
            )
        return cursor.rowcount == 1

    def refund_eligibility(self, organization_id: str) -> dict[str, Any]:
        with self._connect() as connection:
            organization = connection.execute(
                "SELECT * FROM organizations WHERE id = ?",
                (organization_id,),
            ).fetchone()
            if organization is None:
                raise KeyError("Organization not found")
            counts = connection.execute(
                """
                SELECT
                  COALESCE(SUM(CASE WHEN status <> 'failed' THEN 1 ELSE 0 END), 0)
                    AS consumed_jobs,
                  COALESCE(SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END), 0)
                    AS completed_jobs,
                  COALESCE(SUM(CASE
                    WHEN status <> 'failed'
                     AND audit_mode IN (
                       'evidence-pack', 'ai-change-monitor', 'ai-exit-assurance'
                     )
                    THEN 1 ELSE 0 END), 0) AS evidence_pack_jobs
                FROM audit_jobs
                WHERE organization_id = ?
                  AND (? IS NULL OR created_at >= ?)
                """,
                (
                    organization_id,
                    organization["billing_started_at"],
                    organization["billing_started_at"],
                ),
            ).fetchone()
        started_at = organization["billing_started_at"]
        window_ends_at = None
        within_window = False
        if started_at:
            try:
                window_ends_at = (
                    datetime.fromisoformat(started_at)
                    + timedelta(days=REFUND_WINDOW_DAYS)
                ).isoformat()
                within_window = datetime.now(UTC) <= datetime.fromisoformat(
                    window_ends_at
                )
            except ValueError:
                window_ends_at = None
        reasons: list[str] = []
        if organization["plan"] == "trial":
            reasons.append("not_a_paid_plan")
        if not started_at:
            reasons.append("billing_start_date_missing")
        elif not within_window:
            reasons.append("refund_window_expired")
        if int(counts["consumed_jobs"]) > REFUND_MAX_JOBS:
            reasons.append("refund_job_limit_exceeded")
        if int(counts["evidence_pack_jobs"]) > 0:
            reasons.append("evidence_pack_processing_started")
        eligible = not reasons
        return {
            "organization_id": organization["id"],
            "organization_name": organization["name"],
            "plan": organization["plan"],
            "billing_started_at": started_at,
            "refund_window_days": REFUND_WINDOW_DAYS,
            "refund_window_ends_at": window_ends_at,
            "within_refund_window": within_window,
            "max_refundable_jobs": REFUND_MAX_JOBS,
            "completed_jobs": int(counts["completed_jobs"]),
            "consumed_jobs": int(counts["consumed_jobs"]),
            "evidence_pack_jobs": int(counts["evidence_pack_jobs"]),
            "eligible": eligible,
            "recommendation": (
                "approve_refund" if eligible else "manual_review_or_decline"
            ),
            "reasons": reasons,
            "policy": "fair-use-first-purchase-14-days-v1",
        }

    def authenticate(self, token: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT o.*, k.id AS api_key_id, k.name AS api_key_name
                FROM api_keys AS k
                JOIN organizations AS o ON o.id = k.organization_id
                WHERE k.key_hash = ? AND k.revoked_at IS NULL AND o.active = 1
                """,
                (_hash_api_key(token),),
            ).fetchone()
        return dict(row) if row else None

    def account(self, organization_id: str) -> dict[str, Any]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM organizations WHERE id = ?",
                (organization_id,),
            ).fetchone()
        if row is None:
            raise KeyError("Organization not found")
        result = dict(row)
        result["remaining_documents"] = max(
            0, result["monthly_document_limit"] - result["documents_used"]
        )
        return result

    def reserve_job(
        self,
        organization_id: str,
        *,
        filename: str,
        extension: str,
        sha256: str,
        byte_count: int,
        weights: str,
        audit_mode: str,
        audit_profile: str,
        audit_scope: str,
    ) -> tuple[str, Path]:
        job_id = f"job_{uuid4().hex}"
        input_path = self.input_dir / f"{job_id}{extension}"
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            organization = connection.execute(
                "SELECT * FROM organizations WHERE id = ? AND active = 1",
                (organization_id,),
            ).fetchone()
            if organization is None:
                raise PermissionError("Organization is inactive")
            current_period = _period_key()
            used = organization["documents_used"]
            if organization["usage_period"] != current_period:
                used = 0
            if used >= organization["monthly_document_limit"]:
                raise OverflowError("Monthly document quota exhausted")
            connection.execute(
                """
                UPDATE organizations
                SET documents_used = ?, usage_period = ?
                WHERE id = ?
                """,
                (used + 1, current_period, organization_id),
            )
            connection.execute(
                """
                INSERT INTO audit_jobs
                    (id, organization_id, status, filename, extension, sha256,
                     byte_count, weights, audit_mode, audit_profile, audit_scope,
                     input_path, created_at)
                VALUES (?, ?, 'queued', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    organization_id,
                    filename,
                    extension,
                    sha256,
                    byte_count,
                    weights,
                    audit_mode,
                    audit_profile,
                    audit_scope,
                    str(input_path),
                    _utc_now(),
                ),
            )
        return job_id, input_path

    def claim_job(self, job_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE audit_jobs
                SET status = 'running', started_at = ?
                WHERE id = ? AND status = 'queued'
                """,
                (_utc_now(), job_id),
            )
            if cursor.rowcount != 1:
                return None
            row = connection.execute(
                "SELECT * FROM audit_jobs WHERE id = ?",
                (job_id,),
            ).fetchone()
        return dict(row) if row else None

    def complete_job(self, job_id: str, report_path: Path) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE audit_jobs
                SET status = 'completed', report_path = ?, completed_at = ?
                WHERE id = ? AND status = 'running'
                """,
                (str(report_path), _utc_now(), job_id),
            )
            if cursor.rowcount != 1:
                raise RuntimeError("Job is not in running state")

    def fail_job(self, job_id: str, error: str) -> None:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            job = connection.execute(
                "SELECT organization_id, status FROM audit_jobs WHERE id = ?",
                (job_id,),
            ).fetchone()
            if job is None or job["status"] in {"completed", "failed"}:
                return
            connection.execute(
                """
                UPDATE audit_jobs
                SET status = 'failed', error = ?, completed_at = ?
                WHERE id = ?
                """,
                (error[:2000], _utc_now(), job_id),
            )
            connection.execute(
                """
                UPDATE organizations
                SET documents_used = MAX(0, documents_used - 1)
                WHERE id = ?
                """,
                (job["organization_id"],),
            )

    def job_for_org(self, organization_id: str, job_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT * FROM audit_jobs
                WHERE id = ? AND organization_id = ?
                """,
                (job_id, organization_id),
            ).fetchone()
        return dict(row) if row else None

    def delete_job(self, organization_id: str, job_id: str) -> bool:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT input_path, report_path FROM audit_jobs
                WHERE id = ? AND organization_id = ?
                """,
                (job_id, organization_id),
            ).fetchone()
            if row is None:
                return False
            cursor = connection.execute(
                "DELETE FROM audit_jobs WHERE id = ? AND organization_id = ?",
                (job_id, organization_id),
            )
        for key in ("input_path", "report_path"):
            path_value = row[key]
            if path_value:
                Path(path_value).unlink(missing_ok=True)
        return cursor.rowcount == 1

    def requeue_interrupted_jobs(self) -> list[str]:
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE audit_jobs
                SET status = 'queued', started_at = NULL
                WHERE status = 'running'
                """
            )
            rows = connection.execute(
                "SELECT id FROM audit_jobs WHERE status = 'queued' ORDER BY created_at"
            ).fetchall()
        return [row["id"] for row in rows]

    def queued_jobs(self) -> list[str]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id FROM audit_jobs WHERE status = 'queued' ORDER BY created_at"
            ).fetchall()
        return [row["id"] for row in rows]

    def cleanup_expired_reports(self, retention_days: int) -> int:
        cutoff = time.time() - retention_days * 86400
        removed = 0
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, report_path FROM audit_jobs
                WHERE report_path IS NOT NULL AND completed_at IS NOT NULL
                """
            ).fetchall()
            for row in rows:
                path = Path(row["report_path"])
                if path.exists() and path.stat().st_mtime < cutoff:
                    path.unlink(missing_ok=True)
                    connection.execute(
                        "UPDATE audit_jobs SET report_path = NULL WHERE id = ?",
                        (row["id"],),
                    )
                    removed += 1
        return removed


class AuditExecutor:
    def __init__(
        self,
        store: CommercialStore,
        *,
        max_workers: int,
        inline: bool,
    ) -> None:
        self.store = store
        self.inline = inline
        self.pool = None if inline else ThreadPoolExecutor(max_workers=max_workers)

    def submit(self, job_id: str) -> None:
        if self.inline:
            self.process(job_id)
        else:
            assert self.pool is not None
            self.pool.submit(self.process, job_id)

    def process(self, job_id: str) -> None:
        job = self.store.claim_job(job_id)
        if job is None:
            return
        input_path = Path(job["input_path"])
        report_path = self.store.report_dir / f"{job_id}.json"
        try:
            data = input_path.read_bytes()
            mode = str(job["audit_mode"])
            if mode == "commitment":
                report = audit_bytes(
                    data,
                    job["filename"],
                    weight_preset=job["weights"],
                )
            elif mode == "recursive-freedom":
                report = audit_governance_bytes(data, job["filename"])
            elif mode == "ai-revisability":
                report = audit_revisability_bytes(
                    data,
                    job["filename"],
                    profile=str(job["audit_profile"]),
                    scope=str(job["audit_scope"]),
                )
            elif mode == "evidence-pack":
                report = audit_evidence_pack_zip(input_path)
            elif mode == "ai-change-monitor":
                request = ChangeMonitorRequest.model_validate_json(data)
                report = monitor_request_documents(request)
            elif mode == "ai-exit-assurance":
                report = audit_exit_zip(input_path)
            else:
                raise ValueError(f"Unknown audit mode: {mode}")
            temporary = report_path.with_suffix(".json.tmp")
            temporary.write_text(
                json.dumps(
                    report.model_dump(mode="json")
                    if hasattr(report, "model_dump")
                    else report_to_dict(report),
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            temporary.replace(report_path)
            self.store.complete_job(job_id, report_path)
        except Exception as exc:  # noqa: BLE001 - job failures are persisted for the tenant.
            self.store.fail_job(job_id, f"{type(exc).__name__}: {exc}")
        finally:
            input_path.unlink(missing_ok=True)

    def shutdown(self) -> None:
        if self.pool is not None:
            self.pool.shutdown(wait=False, cancel_futures=False)


def _job_payload(job: dict[str, Any]) -> dict[str, Any]:
    return {
        key: job[key]
        for key in (
            "id",
            "status",
            "filename",
            "sha256",
            "byte_count",
            "weights",
            "audit_mode",
            "audit_profile",
            "audit_scope",
            "error",
            "created_at",
            "started_at",
            "completed_at",
        )
    }


def _verify_hmac_signature(
    secret: str,
    body: bytes,
    signature: str,
    timestamp: str,
) -> bool:
    try:
        timestamp_seconds = int(timestamp)
    except ValueError:
        return False
    if abs(int(time.time()) - timestamp_seconds) > 300:
        return False
    signed_payload = f"{timestamp}.".encode() + body
    expected = hmac.new(
        secret.encode(),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()
    normalized = signature.removeprefix("sha256=")
    return hmac.compare_digest(expected, normalized)


def _verify_stripe_signature(
    secret: str,
    body: bytes,
    signature_header: str,
) -> bool:
    parts = [part.split("=", 1) for part in signature_header.split(",") if "=" in part]
    values: dict[str, list[str]] = {}
    for key, value in parts:
        values.setdefault(key, []).append(value)
    timestamp = (values.get("t") or [""])[0]
    try:
        timestamp_seconds = int(timestamp)
    except ValueError:
        return False
    if abs(int(time.time()) - timestamp_seconds) > 300:
        return False
    expected = hmac.new(
        secret.encode(),
        f"{timestamp}.".encode() + body,
        hashlib.sha256,
    ).hexdigest()
    return any(
        hmac.compare_digest(expected, signature) for signature in values.get("v1", [])
    )


def create_commercial_app(settings: ServiceSettings | None = None) -> FastAPI:
    service_settings = settings or ServiceSettings.from_env()
    store = CommercialStore(
        service_settings.data_dir,
        report_retention_days=service_settings.report_retention_days,
    )
    store.initialize()
    executor = AuditExecutor(
        store,
        max_workers=service_settings.max_workers,
        inline=service_settings.inline_worker,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        store.cleanup_expired_reports(service_settings.report_retention_days)
        for job_id in store.requeue_interrupted_jobs():
            executor.submit(job_id)
        try:
            yield
        finally:
            executor.shutdown()

    app = FastAPI(
        title="ESG Commitment Audit Commercial API",
        version=__version__,
        docs_url="/v1/docs",
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.store = store
    app.state.executor = executor
    bearer = HTTPBearer(auto_error=False)

    def current_account(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),  # noqa: B008 - FastAPI dependency signature.
    ) -> dict[str, Any]:
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise HTTPException(status_code=401, detail="Bearer API key required")
        account = store.authenticate(credentials.credentials)
        if account is None:
            raise HTTPException(status_code=401, detail="Invalid or revoked API key")
        return account

    def require_admin(
        x_esg_admin_token: str = Header(""),
    ) -> None:
        expected = service_settings.admin_token
        if not expected:
            raise HTTPException(
                status_code=503,
                detail="Admin authentication is not configured",
            )
        if not x_esg_admin_token or not hmac.compare_digest(
            x_esg_admin_token,
            expected,
        ):
            raise HTTPException(status_code=401, detail="Admin authorization required")

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.get("/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/v1/admin/organizations/{organization_id}/refund-eligibility")
    def admin_refund_eligibility(
        organization_id: str,
        _admin: None = Depends(require_admin),
    ) -> dict[str, Any]:
        try:
            return store.refund_eligibility(organization_id)
        except KeyError as exc:
            raise HTTPException(
                status_code=404, detail="Organization not found"
            ) from exc

    @app.post("/v1/admin/organizations/{organization_id}/deactivate")
    async def admin_deactivate_organization(
        organization_id: str,
        request: Request,
        _admin: None = Depends(require_admin),
    ) -> dict[str, Any]:
        requested_reason = ""
        if request.headers.get("content-length") not in {None, "0"}:
            try:
                payload = await request.json()
            except json.JSONDecodeError as exc:
                raise HTTPException(status_code=400, detail="Invalid JSON") from exc
            if isinstance(payload, dict) and isinstance(payload.get("reason"), str):
                requested_reason = payload["reason"].strip()
        billing_status = (
            "refund_approved"
            if requested_reason == "refund"
            else "manually_deactivated"
        )
        if not store.deactivate_organization(
            organization_id,
            billing_status=billing_status,
        ):
            raise HTTPException(status_code=404, detail="Organization not found")
        return {
            "organization_id": organization_id,
            "active": False,
            "billing_status": billing_status,
        }

    @app.get("/v1/account")
    def account(
        identity: dict[str, Any] = Depends(  # noqa: B008
            current_account
        ),
    ) -> dict[str, Any]:
        result = store.account(identity["id"])
        payload = {
            key: result[key]
            for key in (
                "id",
                "name",
                "plan",
                "active",
                "monthly_document_limit",
                "documents_used",
                "remaining_documents",
                "usage_period",
                "billing_started_at",
            )
        }
        payload.update(suite_capabilities(result["plan"]).model_dump(mode="json"))
        return payload

    @app.post("/v1/audits", status_code=202)
    async def create_audit(
        file: UploadFile = File(...),  # noqa: B008 - FastAPI dependency signature.
        weights: str = Form("default"),
        mode: str = Form("commitment"),
        profile: str = Form("general"),
        scope: str = Form("single_system"),
        identity: dict[str, Any] = Depends(  # noqa: B008
            current_account
        ),
    ) -> JSONResponse:
        filename = Path(file.filename or "upload.txt").name
        extension = Path(filename).suffix.lower()
        mode = mode.strip().lower()
        if mode not in {
            "commitment",
            "recursive-freedom",
            "ai-revisability",
            "evidence-pack",
            "ai-change-monitor",
            "ai-exit-assurance",
        }:
            raise HTTPException(status_code=400, detail="Unknown audit mode")
        archive_mode = mode in {"evidence-pack", "ai-exit-assurance"}
        monitor_mode = mode == "ai-change-monitor"
        if archive_mode and extension != ".zip":
            raise HTTPException(status_code=415, detail="This mode requires a ZIP")
        if monitor_mode and extension != ".json":
            raise HTTPException(status_code=415, detail="Monitor mode requires JSON")
        if (
            not archive_mode
            and not monitor_mode
            and extension not in SUPPORTED_EXTENSIONS
        ):
            raise HTTPException(status_code=415, detail="Unsupported document type")
        if not plan_allows_mode(identity["plan"], mode):  # type: ignore[arg-type]
            raise HTTPException(
                status_code=403,
                detail="This product does not include that audit mode",
            )
        if profile not in {
            "general",
            "news_media",
            "advertising",
            "insurance",
            "industrial_design",
        }:
            raise HTTPException(status_code=400, detail="Unknown review profile")
        if scope not in {"single_system", "vendor_portfolio", "multi_agent"}:
            raise HTTPException(status_code=400, detail="Unknown governance scope")
        max_upload = (
            MAX_EVIDENCE_PACK_BYTES
            if archive_mode
            else 30 * 1024 * 1024
            if monitor_mode
            else MAX_ALLOWED_UPLOAD_BYTES
        )
        data = await file.read(max_upload + 1)
        if len(data) > max_upload:
            raise HTTPException(status_code=413, detail="File exceeds the mode limit")
        plan_upload_limit = (
            MAX_ALLOWED_UPLOAD_BYTES
            if identity["plan"] in {"pro", "enterprise"}
            else DEFAULT_UPLOAD_BYTES
        )
        if not archive_mode and not monitor_mode and len(data) > plan_upload_limit:
            detail = (
                "This plan supports documents up to 20 MB"
                if plan_upload_limit == DEFAULT_UPLOAD_BYTES
                else "File exceeds the service upload limit"
            )
            raise HTTPException(status_code=413, detail=detail)
        if extension == ".pdf" and not archive_mode and not monitor_mode:
            try:
                if len(PdfReader(io.BytesIO(data)).pages) > MAX_PDF_PAGES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"PDF exceeds the {MAX_PDF_PAGES}-page service limit",
                    )
            except HTTPException:
                raise
            except Exception as exc:
                raise HTTPException(status_code=400, detail="Invalid PDF file") from exc
        if mode == "commitment":
            try:
                get_weight_preset(weights)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        try:
            job_id, input_path = store.reserve_job(
                identity["id"],
                filename=filename,
                extension=extension,
                sha256=hashlib.sha256(data).hexdigest(),
                byte_count=len(data),
                weights=weights,
                audit_mode=mode,
                audit_profile=profile,
                audit_scope=scope,
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except OverflowError as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc
        try:
            input_path.write_bytes(data)
        except OSError as exc:
            store.fail_job(job_id, f"Input staging failed: {exc}")
            raise HTTPException(status_code=500, detail="Input staging failed") from exc
        executor.submit(job_id)
        job = store.job_for_org(identity["id"], job_id)
        assert job is not None
        return JSONResponse(
            {
                **_job_payload(job),
                "poll_url": f"/v1/audits/{job_id}",
            },
            status_code=202,
        )

    @app.get("/v1/audits/{job_id}")
    def get_audit(
        job_id: str,
        identity: dict[str, Any] = Depends(  # noqa: B008
            current_account
        ),
    ) -> dict[str, Any]:
        job = store.job_for_org(identity["id"], job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Audit job not found")
        return _job_payload(job)

    @app.get("/v1/audits/{job_id}/report")
    def get_report(
        job_id: str,
        identity: dict[str, Any] = Depends(  # noqa: B008
            current_account
        ),
    ) -> JSONResponse:
        job = store.job_for_org(identity["id"], job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Audit job not found")
        if job["status"] != "completed":
            raise HTTPException(status_code=409, detail="Audit report is not ready")
        if not job["report_path"]:
            raise HTTPException(status_code=410, detail="Audit report has expired")
        path = Path(job["report_path"])
        if not path.exists():
            raise HTTPException(status_code=410, detail="Audit report has expired")
        return JSONResponse(json.loads(path.read_text(encoding="utf-8")))

    @app.delete("/v1/audits/{job_id}", status_code=204)
    def delete_audit(
        job_id: str,
        identity: dict[str, Any] = Depends(  # noqa: B008
            current_account
        ),
    ) -> None:
        if not store.delete_job(identity["id"], job_id):
            raise HTTPException(status_code=404, detail="Audit job not found")

    @app.post("/v1/billing/webhook")
    async def billing_webhook(request: Request) -> dict[str, str]:
        secret = service_settings.billing_webhook_secret
        if not secret:
            raise HTTPException(status_code=503, detail="Billing is not configured")
        body = await request.body()
        signature = request.headers.get("X-ESG-Signature", "")
        timestamp = request.headers.get("X-ESG-Timestamp", "")
        if not _verify_hmac_signature(secret, body, signature, timestamp):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")
        try:
            payload = json.loads(body)
            organization_id = str(payload["organization_id"])
            event = str(payload["event"])
            plan = str(payload["plan"])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise HTTPException(
                status_code=400, detail="Invalid webhook payload"
            ) from exc
        if event not in {
            "subscription.activated",
            "subscription.updated",
            "subscription.cancelled",
            "subscription.ended",
        }:
            raise HTTPException(status_code=400, detail="Unsupported billing event")
        if event == "subscription.cancelled":
            active = True
            billing_status = "cancellation_scheduled"
        elif event == "subscription.ended":
            active = False
            billing_status = "ended"
        else:
            active = True
            billing_status = "active"
        try:
            store.set_plan(
                organization_id,
                plan,
                active=active,
                billing_status=billing_status,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"status": "accepted"}

    @app.post("/v1/billing/stripe-webhook")
    async def stripe_webhook(request: Request) -> dict[str, str]:
        secret = service_settings.stripe_webhook_secret
        if not secret:
            raise HTTPException(
                status_code=503,
                detail="Stripe billing is not configured",
            )
        body = await request.body()
        signature = request.headers.get("Stripe-Signature", "")
        if not _verify_stripe_signature(secret, body, signature):
            raise HTTPException(status_code=401, detail="Invalid Stripe signature")
        try:
            payload = json.loads(body)
            event_type = str(payload["type"])
            stripe_object = payload["data"]["object"]
            metadata = stripe_object.get("metadata") or {}
            organization_id = metadata.get("organization_id") or stripe_object.get(
                "client_reference_id"
            )
            plan = metadata.get("plan")
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise HTTPException(
                status_code=400, detail="Invalid Stripe payload"
            ) from exc
        if not organization_id or plan not in PLAN_LIMITS:
            raise HTTPException(
                status_code=400,
                detail="Stripe metadata must include organization_id and plan",
            )
        active_events = {
            "checkout.session.completed",
            "customer.subscription.created",
            "customer.subscription.updated",
        }
        if event_type == "customer.subscription.deleted":
            active = False
            billing_status = "ended"
        elif event_type in active_events:
            subscription_status = str(stripe_object.get("status") or "active")
            cancel_at_period_end = stripe_object.get("cancel_at_period_end") is True
            if (
                event_type == "customer.subscription.updated"
                and subscription_status
                in {
                    "canceled",
                    "unpaid",
                    "incomplete_expired",
                }
            ):
                active = False
                billing_status = subscription_status
            elif event_type == "customer.subscription.updated" and cancel_at_period_end:
                active = True
                billing_status = "cancellation_scheduled"
            else:
                active = True
                billing_status = "active"
        else:
            return {"status": "ignored"}
        try:
            store.set_plan(
                str(organization_id),
                str(plan),
                active=active,
                billing_status=billing_status,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"status": "accepted"}

    return app


app = create_commercial_app()
