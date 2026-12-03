from __future__ import annotations

import hmac
import os
import tempfile
from io import BytesIO
from pathlib import Path
from urllib.parse import unquote

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from pypdf import PdfReader

from esg_commitment_audit.api import (
    audit_bytes,
    audit_governance_bytes,
    audit_revisability_bytes,
)
from esg_commitment_audit.core_bridge import (
    commitment_to_core,
    revisability_to_core,
    with_core_record,
)
from esg_commitment_audit.change_monitor import monitor_request_documents
from esg_commitment_audit.change_monitor_models import ChangeMonitorRequest
from esg_commitment_audit.evidence_pack import audit_evidence_pack_zip
from esg_commitment_audit.exit_assurance import audit_exit_zip

MAX_UPLOAD_BYTES = 50 * 1024 * 1024
MAX_EVIDENCE_PACK_BYTES = 100 * 1024 * 1024
MAX_MONITOR_REQUEST_BYTES = 30 * 1024 * 1024

app = FastAPI(
    title="ESG Commitment Audit Container",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.state.internal_token = os.environ.get("ESG_INTERNAL_TOKEN", "")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


async def _copy_upload_to_temp(
    request: Request,
    max_bytes: int,
) -> Path:
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > max_bytes:
        raise HTTPException(status_code=413, detail="Upload is too large")
    descriptor, raw_path = tempfile.mkstemp(prefix="ics-evidence-pack-", suffix=".zip")
    path = Path(raw_path)
    total = 0
    try:
        with os.fdopen(descriptor, "wb") as handle:
            async for chunk in request.stream():
                total += len(chunk)
                if total > max_bytes:
                    raise HTTPException(status_code=413, detail="Upload is too large")
                handle.write(chunk)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path


def _require_internal_token(request: Request, supplied: str) -> None:
    expected = request.app.state.internal_token
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Internal authentication is not configured",
        )
    if not supplied or not hmac.compare_digest(
        supplied.encode("utf-8"),
        expected.encode("utf-8"),
    ):
        raise HTTPException(status_code=401, detail="Invalid internal token")


@app.post("/audit")
async def audit(
    request: Request,
    x_esg_filename: str = Header("upload.pdf"),
    x_esg_max_pages: str = Header("100"),
    x_esg_weights: str = Header("default"),
    x_esg_mode: str = Header("commitment"),
    x_esg_profile: str = Header("general"),
    x_esg_scope: str = Header("single_system"),
    x_esg_internal_token: str = Header(""),
) -> JSONResponse:
    _require_internal_token(request, x_esg_internal_token)
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Upload is too large")
    data = await request.body()
    if not data:
        raise HTTPException(status_code=400, detail="Upload is empty")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Upload is too large")
    try:
        max_pages = int(x_esg_max_pages)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="Invalid page limit") from exc
    if max_pages < 1:
        raise HTTPException(status_code=500, detail="Invalid page limit")
    filename = unquote(x_esg_filename)
    mode = x_esg_mode.strip().lower()
    if mode not in {"commitment", "recursive-freedom", "ai-revisability"}:
        raise HTTPException(status_code=400, detail="Unknown audit mode")
    profile = x_esg_profile.strip().lower()
    if profile not in {
        "general",
        "news_media",
        "advertising",
        "insurance",
        "industrial_design",
    }:
        raise HTTPException(status_code=400, detail="Unknown review profile")
    scope = x_esg_scope.strip().lower()
    if scope not in {"single_system", "vendor_portfolio", "multi_agent"}:
        raise HTTPException(status_code=400, detail="Unknown governance scope")
    if filename.lower().endswith(".pdf"):
        try:
            page_count = len(PdfReader(BytesIO(data)).pages)
        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail="The PDF file could not be parsed.",
            ) from exc
        if page_count > max_pages:
            raise HTTPException(
                status_code=413,
                detail=f"PDF exceeds the {max_pages}-page limit",
            )
    try:
        if mode == "recursive-freedom":
            report = audit_governance_bytes(data, filename)
        elif mode == "ai-revisability":
            report = audit_revisability_bytes(
                data,
                filename,
                profile=profile,
                scope=scope,
            )
        else:
            report = audit_bytes(
                data,
                filename=filename,
                weight_preset=x_esg_weights,
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    payload = report.model_dump(mode="json")
    if mode == "ai-revisability":
        payload = with_core_record(payload, revisability_to_core(report))
    elif mode == "commitment":
        if report.commitments:
            payload = with_core_record(payload, commitment_to_core(report))
        else:
            payload["audit_outcome"] = "no_commitments_found"
            payload["message"] = (
                "No forward-looking ESG commitments were found. This does not "
                "prove that the source contains no commitments."
            )
    return JSONResponse(payload)


@app.post("/evidence-pack")
async def evidence_pack(
    request: Request,
    x_esg_filename: str = Header("evidence-pack.zip"),
    x_esg_internal_token: str = Header(""),
) -> JSONResponse:
    _require_internal_token(request, x_esg_internal_token)
    filename = unquote(x_esg_filename)
    if not filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Evidence pack must be a ZIP file")

    upload_path: Path | None = None
    try:
        upload_path = await _copy_upload_to_temp(request, MAX_EVIDENCE_PACK_BYTES)
        report = audit_evidence_pack_zip(upload_path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if upload_path is not None:
            upload_path.unlink(missing_ok=True)
    return JSONResponse(report.model_dump(mode="json"))


@app.post("/change-monitor")
async def change_monitor(
    request: Request,
    x_esg_internal_token: str = Header(""),
) -> JSONResponse:
    _require_internal_token(request, x_esg_internal_token)
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_MONITOR_REQUEST_BYTES:
        raise HTTPException(status_code=413, detail="Monitor request is too large")
    data = await request.body()
    if not data:
        raise HTTPException(status_code=400, detail="Monitor request is empty")
    if len(data) > MAX_MONITOR_REQUEST_BYTES:
        raise HTTPException(status_code=413, detail="Monitor request is too large")
    try:
        monitor_request = ChangeMonitorRequest.model_validate_json(data)
        report = monitor_request_documents(monitor_request)
    except (ValidationError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return JSONResponse(report.model_dump(mode="json"))


@app.post("/exit-assurance")
async def exit_assurance(
    request: Request,
    x_esg_filename: str = Header("exit-assurance.zip"),
    x_esg_scope: str = Header("single_system"),
    x_esg_internal_token: str = Header(""),
) -> JSONResponse:
    _require_internal_token(request, x_esg_internal_token)
    filename = unquote(x_esg_filename)
    if not filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=400,
            detail="Exit-assurance pack must be a ZIP file",
        )
    scope = x_esg_scope.strip().lower()
    if scope not in {"single_system", "vendor_portfolio", "multi_agent"}:
        raise HTTPException(status_code=400, detail="Unknown governance scope")
    upload_path: Path | None = None
    try:
        upload_path = await _copy_upload_to_temp(request, MAX_EVIDENCE_PACK_BYTES)
        report = audit_exit_zip(upload_path)
        if report.scope != scope:
            raise HTTPException(
                status_code=400,
                detail="Exit manifest scope does not match X-ESG-Scope",
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if upload_path is not None:
            upload_path.unlink(missing_ok=True)
    return JSONResponse(report.model_dump(mode="json"))
