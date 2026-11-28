from __future__ import annotations

import json
from pathlib import Path

from validation.esg_five_report_candidate_gate import evaluate_record


def test_five_report_repair_gate_passes() -> None:
    record = json.loads(
        Path("validation/esg_five_report_candidates_2026-11-28.json").read_text(
            encoding="utf-8"
        )
    )

    report = evaluate_record(record)

    assert report["pass"] is True
    assert report["sample_count"] == 5
    assert report["thresholds"]["minimum_unique_candidate_precision"] == 0.9
    assert report["thresholds"]["maximum_duplicate_rate"] == 0.05
    assert len(report["structure_bands"]) >= 2
