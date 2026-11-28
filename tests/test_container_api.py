from __future__ import annotations

import importlib.util
import zipfile
from io import BytesIO
from pathlib import Path
from types import ModuleType

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter


def _load_container_module() -> ModuleType:
    path = Path("cloudflare/container_api.py")
    spec = importlib.util.spec_from_file_location("ics_container_api", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


container_api = _load_container_module()
client = TestClient(container_api.app)
INTERNAL_TOKEN_HEADER = "x-esg-internal-token"
INTERNAL_TOKEN = "test-internal-token"


@pytest.fixture(autouse=True)
def _configured_internal_token():
    previous = container_api.app.state.internal_token
    previous_header = client.headers.get(INTERNAL_TOKEN_HEADER)
    container_api.app.state.internal_token = INTERNAL_TOKEN
    client.headers[INTERNAL_TOKEN_HEADER] = INTERNAL_TOKEN
    yield
    container_api.app.state.internal_token = previous
    if previous_header is None:
        client.headers.pop(INTERNAL_TOKEN_HEADER, None)
    else:
        client.headers[INTERNAL_TOKEN_HEADER] = previous_header


def test_container_fails_closed_when_internal_token_is_not_configured() -> None:
    container_api.app.state.internal_token = ""

    response = client.post(
        "/audit",
        headers={"x-esg-filename": "policy.txt"},
        content=b"Policy text.",
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Internal authentication is not configured"


def test_container_rejects_invalid_internal_token() -> None:
    response = client.post(
        "/audit",
        headers={
            "x-esg-filename": "policy.txt",
            INTERNAL_TOKEN_HEADER: "wrong-token",
        },
        content=b"Policy text.",
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid internal token"


def test_container_routes_ai_policy_mode() -> None:
    response = client.post(
        "/audit",
        headers={
            "x-esg-filename": "ai%20policy.txt",
            "x-esg-mode": "recursive-freedom",
        },
        content=(
            b"Policy owner: Chief AI Officer.\n"
            b"The policy is reviewed annually.\n"
            b"Users may appeal and request human review."
        ),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["report_type"] == "recursive-freedom"
    assert payload["document"]["filename"] == "ai policy.txt"
    assert len(payload["checks"]) == 10


def test_container_routes_ai_revisability_mode() -> None:
    response = client.post(
        "/audit",
        headers={
            "x-esg-filename": "ai-policy.txt",
            "x-esg-mode": "ai-revisability",
            "x-esg-profile": "insurance",
        },
        content=(
            b"An adverse action notice states the reason for the decision. "
            b"A qualified human review is available to contest a denial. "
            b"The policy is reviewed annually."
        ),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["report_type"] == "ai-alignment-revisability"
    assert payload["profile"] == "insurance"
    assert payload["summary"]["check_count"] == 30
    assert payload["cre_record"]["product_id"] == "ai-revisability"


def test_container_rejects_unknown_review_profile() -> None:
    response = client.post(
        "/audit",
        headers={
            "x-esg-filename": "ai-policy.txt",
            "x-esg-mode": "ai-revisability",
            "x-esg-profile": "unknown",
        },
        content=b"AI policy text.",
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unknown review profile"


def test_container_keeps_esg_mode_as_default() -> None:
    response = client.post(
        "/audit",
        headers={"x-esg-filename": "commitment.txt"},
        content=(
            b"The company commits to reducing emissions by 50% by 2030, "
            b"against a 2020 baseline."
        ),
    )

    assert response.status_code == 200
    payload = response.json()
    assert "commitments" in payload
    assert "report_type" not in payload
    assert payload["cre_record"]["product_id"] == "esg-commitment"


def test_container_returns_no_commitments_found_without_core_record() -> None:
    response = client.post(
        "/audit",
        headers={
            "x-esg-filename": "historical-summary.txt",
            "x-esg-mode": "commitment",
        },
        content=(
            b"We reduced emissions by 20% in 2024 and published a sustainability "
            b"report."
        ),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["audit_outcome"] == "no_commitments_found"
    assert payload["summary"]["commitment_count"] == 0
    assert payload["commitments"] == []
    assert "cre_record" not in payload


def test_container_rejects_unknown_mode() -> None:
    response = client.post(
        "/audit",
        headers={
            "x-esg-filename": "policy.txt",
            "x-esg-mode": "unknown",
        },
        content=b"Policy text.",
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unknown audit mode"


def test_container_rejects_pdf_over_page_limit_in_both_modes() -> None:
    writer = PdfWriter()
    for _ in range(101):
        writer.add_blank_page(width=612, height=792)
    output = BytesIO()
    writer.write(output)

    for mode in ("commitment", "recursive-freedom", "ai-revisability"):
        response = client.post(
            "/audit",
            headers={
                "x-esg-filename": "long.pdf",
                "x-esg-mode": mode,
            },
            content=output.getvalue(),
        )
        assert response.status_code == 413
        assert "100-page limit" in response.json()["detail"]


def test_container_routes_evidence_pack_zip() -> None:
    output = BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in Path("examples/evidence-pack").iterdir():
            if path.is_file():
                archive.write(path, path.name)

    response = client.post(
        "/evidence-pack",
        headers={"x-esg-filename": "evidence-pack.zip"},
        content=output.getvalue(),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["report_type"] == "ai-revisability-evidence-pack"
    assert payload["organization"] == "Example AI Company"
    assert payload["promotions"]


def test_container_rejects_invalid_evidence_pack_zip() -> None:
    response = client.post(
        "/evidence-pack",
        headers={"x-esg-filename": "evidence-pack.zip"},
        content=b"not a zip",
    )

    assert response.status_code == 400
    assert "valid ZIP" in response.json()["detail"]
