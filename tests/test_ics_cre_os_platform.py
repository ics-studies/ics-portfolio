from __future__ import annotations

import json

from ics_cre_os.cli import main
from ics_cre_os.measurement import METRIC_METHODS
from ics_cre_os.platform import (
    METRIC_SPECS,
    REQUIRED_SUBSYSTEMS,
    SUBSYSTEM_SPECS,
    evaluate_platform_status,
)
from validation.cre_os_platform_gate import run_gate


def test_structural_platform_requirements_are_complete() -> None:
    status = evaluate_platform_status()
    assert set(METRIC_SPECS) == {"UCS", "RFD", "CRV", "CDI", "MBCL", "CSIA"}
    assert all(
        METRIC_SPECS[metric_id].label == method.label
        and METRIC_SPECS[metric_id].dimensions == method.dimensions
        for metric_id, method in METRIC_METHODS.items()
    )
    assert set(REQUIRED_SUBSYSTEMS).issubset(SUBSYSTEM_SPECS)
    assert status.structural_complete is True
    assert status.six_metrics_complete is True
    assert status.evidence_contract_complete is True
    assert status.portable_record_complete is True
    assert status.measurement_complete is True
    assert status.uncertainty_complete is True
    assert status.cr_csp_complete is True
    assert status.ndss_complete is True
    assert status.sstp_complete is True
    assert status.vgt_complete is True
    assert status.output_modes_complete is True
    assert status.missing_requirements == ()


def test_scientific_and_commercial_completion_are_not_overclaimed() -> None:
    status = evaluate_platform_status()
    assert status.scientific_complete is False
    assert set(status.calibrated_metrics) == set()
    assert set(status.provisional_metrics) == {
        "UCS",
        "RFD",
        "CRV",
        "CDI",
        "MBCL",
        "CSIA",
    }
    assert status.uncalibrated_metrics == ()
    assert status.commercial_release_allowed is True
    assert status.release_state == "founding_customer_release_approved"


def test_cli_reports_structural_platform_status(capsys) -> None:
    assert main(["status"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["structural_complete"] is True
    assert output["scientific_complete"] is False
    assert output["commercial_release_allowed"] is True


def test_recorded_platform_gate_passes_without_release_claims() -> None:
    report = run_gate()
    assert report["summary"] == {
        "checks": 17,
        "passed": 17,
        "failed": 0,
    }
    assert report["decision"]["structural_platform_established"] is True
    assert report["decision"]["may_start_dependent_products"] is True
    assert report["decision"]["scientific_completion"] is False
    assert report["decision"]["commercial_release"] == (
        "founding_customer_release_approved"
    )
