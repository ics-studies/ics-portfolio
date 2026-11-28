from __future__ import annotations

import json
from pathlib import Path

from validation.esg_five_report_candidate_gate import evaluate_record


def test_bhp_final_holdout_failure_is_frozen() -> None:
    record = json.loads(
        Path("validation/esg_holdout_bhp_2026-11-29.json").read_text(
            encoding="utf-8"
        )
    )

    report = evaluate_record(record)
    metrics = report["samples"][0]["metrics"]

    assert report["pass"] is False
    assert metrics["candidates"] == 34
    assert metrics["valid"] == 3
    assert metrics["false_positive"] == 30
    assert metrics["duplicate"] == 1
    assert metrics["unique_candidate_precision"] == 0.0882
    assert metrics["duplicate_rate"] == 0.0294
