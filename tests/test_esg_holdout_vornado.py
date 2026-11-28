from __future__ import annotations

import json
from pathlib import Path

from validation.esg_five_report_candidate_gate import evaluate_record


def test_vornado_holdout_failure_is_frozen_and_not_misreported_as_pass() -> None:
    record = json.loads(
        Path("validation/esg_holdout_vornado_2026-11-28.json").read_text(
            encoding="utf-8"
        )
    )

    report = evaluate_record(record)
    metrics = report["samples"][0]["metrics"]

    assert report["pass"] is False
    assert metrics["candidates"] == 17
    assert metrics["valid"] == 2
    assert metrics["false_positive"] == 15
    assert metrics["duplicate"] == 0
    assert metrics["unique_candidate_precision"] == 0.1176
    assert metrics["duplicate_rate"] == 0.0


def test_vornado_repaired_calibration_passes_after_becoming_development_data() -> None:
    record = json.loads(
        Path("validation/esg_vornado_repair_2026-11-28.json").read_text(
            encoding="utf-8"
        )
    )

    report = evaluate_record(record)
    metrics = report["samples"][0]["metrics"]

    assert report["pass"] is True
    assert metrics["candidates"] == 6
    assert metrics["valid"] == 6
    assert metrics["false_positive"] == 0
    assert metrics["duplicate"] == 0
    assert metrics["unique_candidate_precision"] == 1.0
    assert metrics["duplicate_rate"] == 0.0
