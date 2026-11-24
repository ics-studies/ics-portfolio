from __future__ import annotations

from datetime import UTC, datetime

import pytest

from ics_cre_os.calibration import (
    CalibrationCase,
    CalibrationOrigin,
    CalibrationPolicy,
    evaluate_calibration,
)
from ics_cre_os.models import SourceRef

REVIEWED_AT = datetime(2026, 11, 25, 1, 15, tzinfo=UTC)


def case(
    case_id: str,
    *,
    expected: dict[str, float] | None = None,
    observed: dict[str, float] | None = None,
    expected_status: str = "calculated",
    observed_status: str = "calculated",
    origin: CalibrationOrigin = CalibrationOrigin.REAL_PUBLIC,
    overturned: bool = False,
) -> CalibrationCase:
    return CalibrationCase(
        case_id=case_id,
        metric="CSIA",
        metric_version="2.0.0",
        input_sha256=f"hash:{case_id}",
        expected=expected or {"severity": 0.5},
        observed=observed or {"severity": 0.5},
        expected_status=expected_status,
        observed_status=observed_status,
        origin=origin,
        reviewer_id="author-rule-review",
        reviewed_at=REVIEWED_AT,
        adjudication_ref=f"review:{case_id}",
        source_refs=(
            ()
            if origin == CalibrationOrigin.SYNTHETIC
            else (SourceRef(0, "public-report", version=None, work="PUBLIC"),)
        ),
        human_overturned=overturned,
    )


def test_empty_calibration_cannot_pass() -> None:
    report = evaluate_calibration([], CalibrationPolicy(minimum_cases=1))
    assert report.case_count == 0
    assert report.passed is False
    assert report.mean_absolute_error is None


def test_synthetic_data_cannot_pass_production_gate() -> None:
    report = evaluate_calibration(
        [
            case(
                "synthetic-1",
                origin=CalibrationOrigin.SYNTHETIC,
                overturned=True,
            )
        ],
        CalibrationPolicy(
            minimum_cases=1,
            minimum_overturn_records=1,
        ),
    )
    assert report.synthetic_cases == 1
    assert report.gate_checks["synthetic_data_excluded"] is False
    assert report.passed is False


def test_real_cases_compute_error_and_pass_explicit_policy() -> None:
    report = evaluate_calibration(
        [
            case(
                "real-1",
                expected={"severity": 0.5, "scope": 0.2},
                observed={"severity": 0.55, "scope": 0.25},
                overturned=True,
            ),
            case(
                "real-2",
                expected={"severity": 0.8},
                observed={"severity": 0.75},
            ),
        ],
        CalibrationPolicy(
            minimum_cases=2,
            maximum_mae=0.1,
            maximum_abs_error=0.1,
            minimum_overturn_records=1,
        ),
    )
    assert report.dimension_comparisons == 3
    assert report.mean_absolute_error == pytest.approx(0.05)
    assert report.maximum_absolute_error == pytest.approx(0.05)
    assert report.source_coverage == 1.0
    assert report.overturned_cases == 1
    assert report.passed is True


def test_dimension_gap_and_status_mismatch_fail_gate() -> None:
    report = evaluate_calibration(
        [
            case(
                "gap",
                expected={"severity": 0.5},
                observed={"scope": 0.5},
                observed_status="not_assessable",
                overturned=True,
            )
        ],
        CalibrationPolicy(
            minimum_cases=1,
            minimum_overturn_records=1,
        ),
    )
    assert report.dimension_gap_cases == 1
    assert report.status_mismatch_cases == 1
    assert report.gate_checks["dimension_coverage"] is False
    assert report.gate_checks["status_agreement"] is False
    assert report.passed is False
