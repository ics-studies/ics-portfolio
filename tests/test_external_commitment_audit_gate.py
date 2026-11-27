from __future__ import annotations

import json
from pathlib import Path

from validation.external_commitment_audit_gate import evaluate_record

ROOT = Path(__file__).resolve().parents[1]


def test_external_commitment_audit_samples_pass_quality_gate() -> None:
    record = json.loads(
        (
            ROOT / "validation/external_commitment_audit_validation_2026-11-28.json"
        ).read_text(encoding="utf-8")
    )

    report = evaluate_record(record)

    assert report["pass"] is True
    assert [sample["role"] for sample in report["samples"]] == [
        "regression",
        "holdout",
    ]
    assert all(sample["pass"] for sample in report["samples"])
