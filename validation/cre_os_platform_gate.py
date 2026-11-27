from __future__ import annotations

import argparse
import json
import platform
import sys
from datetime import date
from pathlib import Path
from typing import Any

from ics_cre_os.platform import evaluate_platform_status

ROOT = Path(__file__).resolve().parent.parent


def _load(relative_path: str) -> dict[str, Any]:
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


def run_gate() -> dict[str, Any]:
    status = evaluate_platform_status()
    acceptance = _load("validation/cre_os_acceptance_2026-11-26.json")
    crv = _load(
        ".esg-commitment-audit-service/confidential/2027-program/"
        "crv-calibration-v0.1/cases/crv_discrepancy_20.json"
    )
    crcsp = _load("validation/cre_os_crcsp_scale_2026-11-25.json")
    sstp = _load("validation/cre_os_sstp_quality_2026-11-25.json")
    core_calibration = _load(
        ".esg-commitment-audit-service/confidential/2027-program/"
        "core-metric-calibration-v1/calibration_report.json"
    )

    checks = {
        "six_metric_contracts": status.six_metrics_complete,
        "evidence_contract": status.evidence_contract_complete,
        "portable_record": status.portable_record_complete,
        "measurement_kernel": status.measurement_complete,
        "uncertainty_engine": status.uncertainty_complete,
        "cr_csp": status.cr_csp_complete,
        "ndss": status.ndss_complete,
        "sstp": status.sstp_complete,
        "vgt": status.vgt_complete,
        "ucs_default_vector": status.output_modes_complete,
        "internal_acceptance": (
            acceptance["summary"] == {"checks": 10, "passed": 10, "failed": 0}
        ),
        "crv_twenty_case_gate": crv["numeric_gate"]["status"] == "PASS",
        "core_metric_twenty_case_gate": (
            core_calibration["all_metrics_passed"] is True
            and set(core_calibration["metrics"])
            == {"UCS", "RFD", "CDI", "MBCL", "CSIA"}
        ),
        "cr_csp_scale_baseline": max(
            item["candidate_actions"] for item in crcsp["results"]
        )
        >= 5000,
        "sstp_quality_baseline": (
            sstp["summary"]["scenarios"] == 4
            and sstp["summary"]["quality_passed"] == 4
            and sstp["summary"]["digest_matches"] == 4
        ),
        "scientific_completion_not_overclaimed": (status.scientific_complete is False),
        "commercial_release_gate_passed": (
            status.commercial_release_allowed
            and status.release_state == "founding_customer_release_approved"
        ),
    }
    return {
        "gate": "ics_cre_os_platform_completion",
        "date": date.today().isoformat(),
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
        },
        "platform_status": status.to_dict(),
        "checks": checks,
        "summary": {
            "checks": len(checks),
            "passed": sum(checks.values()),
            "failed": len(checks) - sum(checks.values()),
        },
        "decision": {
            "structural_platform_established": status.structural_complete,
            "may_start_dependent_products": status.structural_complete,
            "scientific_completion": status.scientific_complete,
            "commercial_release": status.release_state,
        },
        "claim_boundary": (
            "This establishes the structural CRE-OS contract and the approved "
            "founding-customer release state. It records provisional "
            "source-adjudicated twenty-case benchmarks for UCS, RFD, CDI, MBCL "
            "and CSIA, but does not establish independent construct validation, "
            "scientific completion or a certification claim."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    report = run_gate()
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if report["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
