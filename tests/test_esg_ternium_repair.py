from __future__ import annotations

import json
from pathlib import Path

from validation.esg_five_report_candidate_gate import evaluate_record


def test_ternium_repaired_development_sample_passes() -> None:
    record = json.loads(
        Path("validation/esg_ternium_repair_2026-11-29.json").read_text(
            encoding="utf-8"
        )
    )

    report = evaluate_record(record)
    metrics = report["samples"][0]["metrics"]

    assert report["pass"] is True
    assert metrics["candidates"] == 4
    assert metrics["valid"] == 4
    assert metrics["false_positive"] == 0
    assert metrics["duplicate"] == 0
    assert metrics["unique_candidate_precision"] == 1.0
