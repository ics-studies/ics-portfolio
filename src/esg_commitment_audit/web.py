from __future__ import annotations

import tempfile
from importlib.resources import files
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .api import (
    audit_bytes,
    audit_revisability_bytes,
    audit_revisability_text,
    audit_revisability_version_bytes,
    audit_text,
)
from .change_monitor import monitor_document_versions
from .change_monitor_report import (
    change_monitor_report_to_dict,
    render_change_monitor_html,
    render_change_monitor_markdown,
)
from .evidence_pack import audit_evidence_pack_bundle
from .evidence_pack_report import (
    render_evidence_pack_html,
    render_evidence_pack_markdown,
)
from .exit_assurance import audit_exit_zip
from .exit_assurance_report import (
    exit_assurance_report_to_dict,
    render_exit_assurance_html,
    render_exit_assurance_markdown,
)
from .report import render_html, render_markdown, report_to_dict
from .revisability_report import (
    render_revisability_html,
    render_revisability_markdown,
    revisability_report_to_dict,
)
from .revisability_version_report import (
    render_version_trace_html,
    render_version_trace_markdown,
    version_trace_report_to_dict,
)

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_EVIDENCE_PACK_UPLOAD_BYTES = 200 * 1024 * 1024


class TextAuditRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2_000_000)
    filename: str = "pasted-text.txt"
    weights: str = "default"


class RevisabilityTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2_000_000)
    filename: str = "ai-policy.txt"
    profile: str = "general"
    scope: str = "single_system"


class MonitorTextRequest(BaseModel):
    previous_text: str = Field(min_length=1, max_length=2_000_000)
    current_text: str = Field(min_length=1, max_length=2_000_000)
    previous_filename: str = "previous.md"
    current_filename: str = "current.md"
    source_id: str = "local-source"
    source_label: str = "Local source"
    profile: str = "general"
    scope: str = "single_system"


def create_app() -> FastAPI:
    resource_root = files("esg_commitment_audit").joinpath("resources")
    static_root = resource_root.joinpath("static")
    template_root = resource_root.joinpath("templates")

    app = FastAPI(
        title="ESG Commitment Audit Workbench",
        version=__version__,
        docs_url="/api/docs",
        redoc_url=None,
    )
    app.mount("/static", StaticFiles(directory=str(static_root)), name="static")

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        )
        return response

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(str(template_root.joinpath("index.html")))

    @app.get("/revisability", include_in_schema=False)
    def revisability_index() -> FileResponse:
        return FileResponse(str(template_root.joinpath("revisability.html")))

    @app.get("/revisability/versions", include_in_schema=False)
    def revisability_versions_index() -> FileResponse:
        return FileResponse(str(template_root.joinpath("revisability_versions.html")))

    @app.get("/revisability/evidence", include_in_schema=False)
    def revisability_evidence_index() -> FileResponse:
        return FileResponse(str(template_root.joinpath("evidence_pack.html")))

    @app.get("/revisability/monitor", include_in_schema=False)
    def revisability_monitor() -> FileResponse:
        return FileResponse(str(template_root.joinpath("change_monitor.html")))

    @app.get("/revisability/exit", include_in_schema=False)
    def revisability_exit() -> FileResponse:
        return FileResponse(str(template_root.joinpath("exit_assurance.html")))

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    def response_payload(report) -> JSONResponse:
        return JSONResponse(
            {
                "report": report_to_dict(report),
                "markdown": render_markdown(report),
                "html": render_html(report),
            }
        )

    def revisability_response_payload(report) -> JSONResponse:
        return JSONResponse(
            {
                "report": revisability_report_to_dict(report),
                "markdown": render_revisability_markdown(report),
                "html": render_revisability_html(report),
            }
        )

    def version_trace_response_payload(report) -> JSONResponse:
        return JSONResponse(
            {
                "report": version_trace_report_to_dict(report),
                "markdown": render_version_trace_markdown(report),
                "html": render_version_trace_html(report),
            }
        )

    def evidence_pack_response_payload(report) -> JSONResponse:
        return JSONResponse(
            {
                "report": report.model_dump(mode="json"),
                "markdown": render_evidence_pack_markdown(report),
                "html": render_evidence_pack_html(report),
            }
        )

    def monitor_response_payload(report) -> JSONResponse:
        return JSONResponse(
            {
                "report": change_monitor_report_to_dict(report),
                "markdown": render_change_monitor_markdown(report),
                "html": render_change_monitor_html(report),
            }
        )

    def exit_response_payload(report) -> JSONResponse:
        return JSONResponse(
            {
                "report": exit_assurance_report_to_dict(report),
                "markdown": render_exit_assurance_markdown(report),
                "html": render_exit_assurance_html(report),
            }
        )

    @app.post("/api/audit")
    async def audit_upload(
        file: UploadFile = File(...),  # noqa: B008 - standard FastAPI dependency signature.
        weights: str = Form("default"),
    ) -> JSONResponse:
        data = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413, detail="File exceeds the 20 MB local limit."
            )
        try:
            report = audit_bytes(
                data, file.filename or "upload.txt", weight_preset=weights
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return response_payload(report)

    @app.post("/api/audit-text")
    def audit_pasted_text(request: TextAuditRequest) -> JSONResponse:
        try:
            report = audit_text(
                request.text,
                filename=request.filename,
                weight_preset=request.weights,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return response_payload(report)

    @app.post("/api/revisability")
    async def revisability_upload(
        file: UploadFile = File(...),  # noqa: B008 - standard FastAPI dependency signature.
        profile: str = Form("general"),
        scope: str = Form("single_system"),
    ) -> JSONResponse:
        data = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail="File exceeds the 20 MB local limit.",
            )
        try:
            report = audit_revisability_bytes(
                data,
                file.filename or "ai-policy.txt",
                profile=profile,
                scope=scope,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return revisability_response_payload(report)

    @app.post("/api/revisability-text")
    def revisability_pasted_text(
        request: RevisabilityTextRequest,
    ) -> JSONResponse:
        try:
            report = audit_revisability_text(
                request.text,
                filename=request.filename,
                profile=request.profile,
                scope=request.scope,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return revisability_response_payload(report)

    @app.post("/api/revisability-version")
    async def revisability_version_upload(
        previous_file: UploadFile = File(...),  # noqa: B008
        current_file: UploadFile = File(...),  # noqa: B008
        profile: str = Form("general"),
        scope: str = Form("single_system"),
    ) -> JSONResponse:
        previous_data = await previous_file.read(MAX_UPLOAD_BYTES + 1)
        current_data = await current_file.read(MAX_UPLOAD_BYTES + 1)
        if (
            len(previous_data) > MAX_UPLOAD_BYTES
            or len(current_data) > MAX_UPLOAD_BYTES
        ):
            raise HTTPException(
                status_code=413,
                detail="Each file must be no larger than the 20 MB local limit.",
            )
        try:
            report = audit_revisability_version_bytes(
                previous_data,
                previous_file.filename or "previous-ai-policy.txt",
                current_data,
                current_file.filename or "current-ai-policy.txt",
                profile=profile,
                scope=scope,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return version_trace_response_payload(report)

    @app.post("/api/evidence-pack")
    async def evidence_pack_upload(
        file: UploadFile = File(...),  # noqa: B008 - standard FastAPI signature.
    ) -> JSONResponse:
        if not (file.filename or "").lower().endswith(".zip"):
            raise HTTPException(
                status_code=400,
                detail="Evidence packs must be uploaded as a ZIP archive.",
            )

        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="ics-evidence-upload-",
                suffix=".zip",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                total = 0
                while chunk := await file.read(1024 * 1024):
                    total += len(chunk)
                    if total > MAX_EVIDENCE_PACK_UPLOAD_BYTES:
                        raise HTTPException(
                            status_code=413,
                            detail="Evidence-pack ZIP exceeds the 200 MB limit.",
                        )
                    temporary.write(chunk)
            report = audit_evidence_pack_bundle(temporary_path)
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
        return evidence_pack_response_payload(report)

    @app.post("/api/monitor")
    async def monitor_upload(
        previous_file: UploadFile = File(...),  # noqa: B008
        current_file: UploadFile = File(...),  # noqa: B008
        source_id: str = Form("local-source"),
        source_label: str = Form("Local source"),
        profile: str = Form("general"),
        scope: str = Form("single_system"),
    ) -> JSONResponse:
        previous_data = await previous_file.read(MAX_UPLOAD_BYTES + 1)
        current_data = await current_file.read(MAX_UPLOAD_BYTES + 1)
        if (
            len(previous_data) > MAX_UPLOAD_BYTES
            or len(current_data) > MAX_UPLOAD_BYTES
        ):
            raise HTTPException(
                status_code=413,
                detail="Each snapshot must be no larger than 20 MB.",
            )
        try:
            report = monitor_document_versions(
                previous_data,
                previous_file.filename or "previous.md",
                current_data,
                current_file.filename or "current.md",
                source_id=source_id,
                source_label=source_label,
                profile=profile,
                scope=scope,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return monitor_response_payload(report)

    @app.post("/api/monitor-text")
    def monitor_text(request: MonitorTextRequest) -> JSONResponse:
        try:
            report = monitor_document_versions(
                request.previous_text.encode("utf-8"),
                request.previous_filename,
                request.current_text.encode("utf-8"),
                request.current_filename,
                source_id=request.source_id,
                source_label=request.source_label,
                profile=request.profile,
                scope=request.scope,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return monitor_response_payload(report)

    @app.post("/api/exit-assurance")
    async def exit_assurance_upload(
        file: UploadFile = File(...),  # noqa: B008
    ) -> JSONResponse:
        if not (file.filename or "").lower().endswith(".zip"):
            raise HTTPException(
                status_code=400,
                detail="Exit Assurance requires a ZIP archive.",
            )
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="ics-exit-upload-",
                suffix=".zip",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                total = 0
                while chunk := await file.read(1024 * 1024):
                    total += len(chunk)
                    if total > MAX_EVIDENCE_PACK_UPLOAD_BYTES:
                        raise HTTPException(
                            status_code=413,
                            detail="Exit-assurance ZIP exceeds the 200 MB limit.",
                        )
                    temporary.write(chunk)
            report = audit_exit_zip(temporary_path)
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
        return exit_response_payload(report)

    return app


app = create_app()
