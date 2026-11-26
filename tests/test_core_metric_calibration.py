from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from ics_cre_os.calibration import (
    CalibrationCase,
    CalibrationOrigin,
    CalibrationPolicy,
    evaluate_calibration,
)
from ics_cre_os.models import SourceRef

ROOT = Path(__file__).resolve().parents[1]
CALIBRATION_DIR = (
    ROOT / ".esg-commitment-audit-service/confidential/2027-program/"
    "core-metric-calibration-v1"
)


def test_five_core_metric_calibrations_pass_recorded_gate() -> None:
    report = json.loads(
        (CALIBRATION_DIR / "calibration_report.json").read_text(encoding="utf-8")
    )
    assert report["all_metrics_passed"] is True
    assert report["scientific_validation"] is False
    assert set(report["metrics"]) == {"UCS", "RFD", "CDI", "MBCL", "CSIA"}

    for metric in report["metrics"]:
        dataset = json.loads(
            (CALIBRATION_DIR / f"{metric.lower()}_cases.json").read_text(
                encoding="utf-8"
            )
        )
        policy = CalibrationPolicy(**dataset["policy"])
        cases = []
        for raw in dataset["cases"]:
            assert len(raw["input_sha256"]) == 64
            int(raw["input_sha256"], 16)
            assert raw["source_refs"]
            cases.append(
                CalibrationCase(
                    case_id=raw["case_id"],
                    metric=raw["metric"],
                    metric_version=raw["metric_version"],
                    input_sha256=raw["input_sha256"],
                    expected=raw["expected"],
                    observed=raw["observed"],
                    expected_status=raw["expected_status"],
                    observed_status=raw["observed_status"],
                    origin=CalibrationOrigin(raw["origin"]),
                    reviewer_id=raw["reviewer_id"],
                    reviewed_at=datetime.fromisoformat(raw["reviewed_at"]),
                    adjudication_ref=raw["adjudication_ref"],
                    source_refs=tuple(
                        SourceRef(**source) for source in raw["source_refs"]
                    ),
                    human_overturned=raw["human_overturned"],
                )
            )

        recalculation = evaluate_calibration(cases, policy)
        assert recalculation.passed is True
        assert recalculation.case_count == 20
        assert recalculation.source_coverage == 1.0
        assert recalculation.synthetic_cases == 0
        assert recalculation.dimension_gap_cases == 0
        assert recalculation.overturned_cases >= 1
