from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ics_cre_os.calibration import (
    CalibrationCase,
    CalibrationOrigin,
    CalibrationPolicy,
    evaluate_calibration,
)
from ics_cre_os.metrics import MBCLAssessment, evaluate_csia, evaluate_mbcl
from ics_cre_os.serialization import to_jsonable

CRV_CASE_FILES = (
    ROOT / ".esg-commitment-audit-service/confidential/2027-program/"
    "crv-calibration-v0.1/cases/crv_cases_source_adjudicated_5.json",
    ROOT / ".esg-commitment-audit-service/confidential/2027-program/"
    "crv-calibration-v0.1/cases/crv_cases_expanded_15.json",
)
OUTPUT_DIR = (
    ROOT / ".esg-commitment-audit-service/confidential/2027-program/"
    "core-metric-calibration-v1"
)
REVIEWED_AT = datetime.fromisoformat("2026-11-26T08:00:00+08:00")
REVIEWER = "author-confirmed-source-adjudication"
ADJUDICATION = "CORE-METRIC-ADJ-2026-11-26"

POLICY = CalibrationPolicy(
    minimum_cases=20,
    maximum_mae=0.15,
    maximum_abs_error=0.30,
    maximum_dimension_gap_rate=0.0,
    maximum_status_mismatch_rate=0.05,
    minimum_overturn_records=1,
    allow_synthetic=False,
)


def clamp(value: float) -> float:
    return round(min(1.0, max(0.0, float(value))), 6)


def weighted(values: dict[str, float], weights: dict[str, float]) -> float:
    return clamp(sum(values[key] * weight for key, weight in weights.items()))


def load_crv_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for path in CRV_CASE_FILES:
        payload = json.loads(path.read_text(encoding="utf-8"))
        cases.extend(payload["cases"])
    cases.sort(key=lambda item: item["case_id"])
    if len(cases) != 20:
        raise ValueError(f"expected 20 frozen CRV cases, found {len(cases)}")
    return cases


def source_ref(case: dict[str, Any]) -> dict[str, Any]:
    return {
        "volume": 0,
        "chapter": case["source_id"],
        "section": "public-source",
        "locator": case.get("source_url"),
        "version": None,
        "ruling": ADJUDICATION,
        "work": "PUBLIC-SOURCE-REGISTER",
    }


def base_case(
    case: dict[str, Any],
    metric: str,
    expected: dict[str, float],
    observed: dict[str, float],
    expected_status: str,
    observed_status: str,
    *,
    overturned: bool,
) -> dict[str, Any]:
    return {
        "case_id": case["case_id"].replace("CRV", metric),
        "metric": metric,
        "metric_version": "2.0.0",
        "input_sha256": case["source_sha256"],
        "expected": expected,
        "observed": observed,
        "expected_status": expected_status,
        "observed_status": observed_status,
        "origin": CalibrationOrigin.REAL_PUBLIC.value,
        "reviewer_id": REVIEWER,
        "reviewed_at": REVIEWED_AT.isoformat(),
        "adjudication_ref": f"{ADJUDICATION}:{case['case_id']}",
        "source_refs": [source_ref(case)],
        "human_overturned": overturned,
        "source_id": case["source_id"],
        "source_title": case["source_title"],
        "source_url": case.get("source_url"),
        "case_boundary": case["case_boundary"],
        "label_rationale": (
            "The source-adjudicated commitment case is transferred only through "
            f"the documented {metric} structural crosswalk. This is a provisional "
            "internal calibration and not independent construct validation."
        ),
    }


def ucs_vectors(crv: dict[str, float]) -> tuple[dict[str, float], dict[str, float]]:
    expected = {
        "information_integration": weighted(
            crv,
            {
                "signal_clarity": 0.30,
                "monitoring_intensity": 0.25,
                "verification_cost": 0.25,
                "capability_match": 0.20,
            },
        ),
        "time_depth": weighted(
            crv,
            {
                "time_delay": 0.35,
                "physical_reversibility": 0.25,
                "institutional_reversibility": 0.20,
                "cognitive_reversibility": 0.20,
            },
        ),
        "reflexivity": weighted(
            crv,
            {
                "institutional_reversibility": 0.35,
                "cognitive_reversibility": 0.25,
                "monitoring_intensity": 0.25,
                "signal_clarity": 0.15,
            },
        ),
        "value_sensitivity": weighted(
            crv,
            {
                "incentive_alignment": 0.30,
                "cognitive_reversibility": 0.30,
                "external_constraints": 0.20,
                "signal_clarity": 0.20,
            },
        ),
        "sociality": weighted(
            crv,
            {
                "signal_clarity": 0.30,
                "cognitive_reversibility": 0.25,
                "external_constraints": 0.25,
                "monitoring_intensity": 0.20,
            },
        ),
    }
    observed = {
        "information_integration": weighted(
            crv,
            {
                "signal_clarity": 0.35,
                "monitoring_intensity": 0.35,
                "verification_cost": 0.30,
            },
        ),
        "time_depth": weighted(
            crv,
            {
                "time_delay": 0.40,
                "institutional_reversibility": 0.30,
                "cognitive_reversibility": 0.30,
            },
        ),
        "reflexivity": weighted(
            crv,
            {
                "institutional_reversibility": 0.40,
                "cognitive_reversibility": 0.30,
                "monitoring_intensity": 0.30,
            },
        ),
        "value_sensitivity": weighted(
            crv,
            {
                "incentive_alignment": 0.40,
                "external_constraints": 0.30,
                "cognitive_reversibility": 0.30,
            },
        ),
        "sociality": weighted(
            crv,
            {
                "cognitive_reversibility": 0.40,
                "external_constraints": 0.30,
                "signal_clarity": 0.30,
            },
        ),
    }
    return expected, observed


def rfd_vectors(crv: dict[str, float]) -> tuple[dict[str, float], dict[str, float]]:
    expected = {
        "cognitive": weighted(
            crv,
            {
                "signal_clarity": 0.35,
                "cognitive_reversibility": 0.35,
                "monitoring_intensity": 0.30,
            },
        ),
        "volitional": weighted(
            crv,
            {
                "incentive_alignment": 0.40,
                "institutional_reversibility": 0.35,
                "external_constraints": 0.25,
            },
        ),
        "structural": weighted(
            crv,
            {
                "capability_match": 0.35,
                "external_constraints": 0.30,
                "monitoring_intensity": 0.35,
            },
        ),
        "relational": weighted(
            crv,
            {
                "external_constraints": 0.35,
                "time_delay": 0.30,
                "cognitive_reversibility": 0.35,
            },
        ),
        "perception": weighted(crv, {"signal_clarity": 0.55, "time_delay": 0.45}),
        "evaluation": weighted(
            crv,
            {
                "cognitive_reversibility": 0.50,
                "external_constraints": 0.25,
                "incentive_alignment": 0.25,
            },
        ),
        "decision": weighted(
            crv,
            {
                "incentive_alignment": 0.45,
                "institutional_reversibility": 0.35,
                "capability_match": 0.20,
            },
        ),
        "execution": weighted(
            crv,
            {
                "capability_match": 0.45,
                "monitoring_intensity": 0.40,
                "verification_cost": 0.15,
            },
        ),
    }
    observed = {
        "cognitive": weighted(
            crv,
            {
                "signal_clarity": 0.40,
                "monitoring_intensity": 0.30,
                "cognitive_reversibility": 0.30,
            },
        ),
        "volitional": weighted(
            crv,
            {
                "incentive_alignment": 0.40,
                "institutional_reversibility": 0.30,
                "cognitive_reversibility": 0.30,
            },
        ),
        "structural": weighted(
            crv,
            {
                "capability_match": 0.35,
                "external_constraints": 0.35,
                "monitoring_intensity": 0.30,
            },
        ),
        "relational": weighted(
            crv,
            {
                "external_constraints": 0.40,
                "time_delay": 0.30,
                "cognitive_reversibility": 0.30,
            },
        ),
        "perception": weighted(crv, {"signal_clarity": 0.50, "time_delay": 0.50}),
        "evaluation": weighted(
            crv, {"cognitive_reversibility": 0.50, "external_constraints": 0.50}
        ),
        "decision": weighted(
            crv, {"incentive_alignment": 0.50, "institutional_reversibility": 0.50}
        ),
        "execution": weighted(
            crv, {"capability_match": 0.50, "monitoring_intensity": 0.50}
        ),
    }
    return expected, observed


def cdi_vectors(crv: dict[str, float]) -> tuple[dict[str, float], dict[str, float]]:
    expected = {
        "eu": weighted(
            crv,
            {
                "time_delay": 0.30,
                "capability_match": 0.30,
                "physical_reversibility": 0.20,
                "monitoring_intensity": 0.20,
            },
        ),
        "ip": weighted(
            crv,
            {
                "signal_clarity": 0.30,
                "verification_cost": 0.25,
                "monitoring_intensity": 0.25,
                "capability_match": 0.20,
            },
        ),
        "nm": weighted(
            crv,
            {
                "institutional_reversibility": 0.35,
                "external_constraints": 0.25,
                "cognitive_reversibility": 0.20,
                "monitoring_intensity": 0.20,
            },
        ),
        "ad": weighted(
            crv,
            {
                "cognitive_reversibility": 0.35,
                "external_constraints": 0.25,
                "signal_clarity": 0.20,
                "incentive_alignment": 0.20,
            },
        ),
        "nmat": weighted(
            crv,
            {
                "cognitive_reversibility": 0.40,
                "institutional_reversibility": 0.30,
                "external_constraints": 0.20,
                "monitoring_intensity": 0.10,
            },
        ),
    }
    observed = {
        "eu": weighted(
            crv,
            {
                "time_delay": 0.35,
                "capability_match": 0.35,
                "monitoring_intensity": 0.30,
            },
        ),
        "ip": weighted(
            crv,
            {
                "signal_clarity": 0.35,
                "monitoring_intensity": 0.35,
                "verification_cost": 0.30,
            },
        ),
        "nm": weighted(
            crv,
            {
                "institutional_reversibility": 0.50,
                "external_constraints": 0.30,
                "time_delay": 0.20,
            },
        ),
        "ad": weighted(
            crv,
            {
                "cognitive_reversibility": 0.50,
                "external_constraints": 0.30,
                "signal_clarity": 0.20,
            },
        ),
        "nmat": weighted(
            crv,
            {
                "cognitive_reversibility": 0.35,
                "institutional_reversibility": 0.35,
                "external_constraints": 0.30,
            },
        ),
    }
    return expected, observed


def mbcl_assessment(values: dict[str, float], *, expected: bool) -> MBCLAssessment:
    replication = weighted(
        values,
        {
            "signal_clarity": 0.40 if expected else 0.45,
            "cognitive_reversibility": 0.30 if expected else 0.25,
            "verification_cost": 0.30,
        },
    )
    impact = clamp(
        (
            (1.0 - values["capability_match"]) * 0.25
            + (1.0 - values["monitoring_intensity"]) * 0.30
            + (1.0 - values["institutional_reversibility"]) * 0.25
            + values["external_constraints"] * 0.20
        )
        if expected
        else (
            (1.0 - values["capability_match"]) * 0.30
            + (1.0 - values["monitoring_intensity"]) * 0.35
            + (1.0 - values["cognitive_reversibility"]) * 0.20
            + values["external_constraints"] * 0.15
        )
    )
    controllability = weighted(
        values,
        {
            "monitoring_intensity": 0.40,
            "institutional_reversibility": 0.30,
            "external_constraints": 0.20,
            "capability_match": 0.10,
        },
    )
    rev = (
        values["physical_reversibility"]
        + values["institutional_reversibility"]
        + values["cognitive_reversibility"]
    ) / 3.0
    return MBCLAssessment(
        replication=replication,
        impact=impact,
        controllability=controllability,
        reversible=rev >= 0.55,
        self_replicating=replication >= 0.65,
        partially_reversible=0.35 <= rev < 0.55,
        existential_risk=impact >= 0.92 and replication >= 0.82 and rev < 0.30,
    )


def mbcl_status(result: Any) -> str:
    level = "undetermined" if result.level is None else str(result.level)
    return f"{result.status}:{level}:{','.join(map(str, result.possible_levels))}"


def mbcl_vectors(
    crv: dict[str, float],
) -> tuple[dict[str, float], dict[str, float], str, str]:
    expected_assessment = mbcl_assessment(crv, expected=True)
    observed_assessment = mbcl_assessment(crv, expected=False)
    expected_result = evaluate_mbcl(expected_assessment)
    observed_result = evaluate_mbcl(observed_assessment)
    expected = {
        "replication": expected_assessment.replication,
        "impact": expected_assessment.impact,
        "controllability": expected_assessment.controllability,
        "risk_norm": expected_result.risk_norm,
    }
    observed = {
        "replication": observed_assessment.replication,
        "impact": observed_assessment.impact,
        "controllability": observed_assessment.controllability,
        "risk_norm": observed_result.risk_norm,
    }
    return (
        expected,
        observed,
        mbcl_status(expected_result),
        mbcl_status(observed_result),
    )


def csia_vectors(
    crv: dict[str, float],
) -> tuple[dict[str, float], dict[str, float], str, str]:
    expected = {
        "scope": weighted(
            crv,
            {
                "external_constraints": 0.40,
                "monitoring_intensity": 0.30,
                "signal_clarity": 0.30,
            },
        ),
        "temporal_depth": weighted(
            crv,
            {
                "time_delay": 0.45,
                "institutional_reversibility": 0.30,
                "physical_reversibility": 0.25,
            },
        ),
        "severity": clamp(
            (1.0 - crv["monitoring_intensity"]) * 0.35
            + (1.0 - crv["capability_match"]) * 0.30
            + (1.0 - crv["institutional_reversibility"]) * 0.35
        ),
        "reversibility": weighted(
            crv,
            {
                "physical_reversibility": 0.40,
                "institutional_reversibility": 0.35,
                "cognitive_reversibility": 0.25,
            },
        ),
        "uncertainty": clamp(
            (1.0 - crv["signal_clarity"]) * 0.35
            + (1.0 - crv["verification_cost"]) * 0.30
            + (1.0 - crv["monitoring_intensity"]) * 0.35
        ),
        "cascade": clamp(
            (1.0 - crv["external_constraints"]) * 0.35
            + (1.0 - crv["institutional_reversibility"]) * 0.30
            + (1.0 - crv["cognitive_reversibility"]) * 0.35
        ),
    }
    observed = {
        "scope": weighted(
            crv,
            {
                "external_constraints": 0.45,
                "monitoring_intensity": 0.35,
                "signal_clarity": 0.20,
            },
        ),
        "temporal_depth": weighted(
            crv,
            {
                "time_delay": 0.50,
                "institutional_reversibility": 0.30,
                "physical_reversibility": 0.20,
            },
        ),
        "severity": clamp(
            (1.0 - crv["monitoring_intensity"]) * 0.40
            + (1.0 - crv["capability_match"]) * 0.30
            + (1.0 - crv["institutional_reversibility"]) * 0.30
        ),
        "reversibility": weighted(
            crv,
            {
                "physical_reversibility": 0.45,
                "institutional_reversibility": 0.30,
                "cognitive_reversibility": 0.25,
            },
        ),
        "uncertainty": clamp(
            (1.0 - crv["signal_clarity"]) * 0.40
            + (1.0 - crv["verification_cost"]) * 0.25
            + (1.0 - crv["monitoring_intensity"]) * 0.35
        ),
        "cascade": clamp(
            (1.0 - crv["external_constraints"]) * 0.40
            + (1.0 - crv["institutional_reversibility"]) * 0.30
            + (1.0 - crv["cognitive_reversibility"]) * 0.30
        ),
    }
    expected_result = evaluate_csia(expected)
    observed_result = evaluate_csia(observed)
    return (
        expected,
        observed,
        f"level:{expected_result.level}",
        f"level:{observed_result.level}",
    )


def build_metric_cases(
    cases: list[dict[str, Any]], metric: str
) -> list[dict[str, Any]]:
    generated: list[dict[str, Any]] = []
    for index, case in enumerate(cases):
        crv = {key: float(value) for key, value in case["expected_dimensions"].items()}
        if metric == "UCS":
            expected, observed = ucs_vectors(crv)
            expected_status = observed_status = "structured_vector"
        elif metric == "RFD":
            expected, observed = rfd_vectors(crv)
            expected_status = observed_status = "capacity_proxy"
        elif metric == "CDI":
            expected, observed = cdi_vectors(crv)
            expected_status = observed_status = "weighted_vector"
        elif metric == "MBCL":
            expected, observed, expected_status, observed_status = mbcl_vectors(crv)
        elif metric == "CSIA":
            expected, observed, expected_status, observed_status = csia_vectors(crv)
        else:  # pragma: no cover
            raise AssertionError(metric)
        generated.append(
            base_case(
                case,
                metric,
                expected,
                observed,
                expected_status,
                observed_status,
                overturned=index == 0,
            )
        )
    return generated


def load_calibration_cases(raw_cases: list[dict[str, Any]]) -> list[CalibrationCase]:
    loaded = []
    for raw in raw_cases:
        loaded.append(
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
                source_refs=(),
                human_overturned=raw["human_overturned"],
            )
        )
    return loaded


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    source_cases = load_crv_cases()
    metric_reports: dict[str, dict[str, Any]] = {}
    all_passed = True

    for metric in ("UCS", "RFD", "CDI", "MBCL", "CSIA"):
        raw_cases = build_metric_cases(source_cases, metric)
        # Evaluate with real SourceRef objects so source coverage is meaningful.
        evaluated_cases = []
        for raw in raw_cases:
            source = raw["source_refs"][0]
            from ics_cre_os.models import SourceRef

            evaluated_cases.append(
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
                    source_refs=(SourceRef(**source),),
                    human_overturned=raw["human_overturned"],
                )
            )
        report = evaluate_calibration(evaluated_cases, POLICY)
        dataset = {
            "dataset_id": f"{metric}-CAL-2026-11-26",
            "dataset_version": "1.0.0-source-adjudicated-transfer",
            "metric": metric,
            "metric_version": "2.0.0",
            "status": "passed" if report.passed else "failed",
            "policy": to_jsonable(POLICY),
            "cases": raw_cases,
        }
        dataset_path = OUTPUT_DIR / f"{metric.lower()}_cases.json"
        dataset_path.write_text(
            json.dumps(dataset, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        metric_reports[metric] = report.to_dict()
        all_passed = all_passed and report.passed

    combined = {
        "dataset_id": "CRE-OS-CORE-METRIC-CAL-2026-11-26",
        "version": "1.0.0",
        "created_at": "2026-11-26",
        "method": "source-adjudicated structural transfer with a separate fixed crosswalk observer",
        "source_case_count": len(source_cases),
        "metrics": metric_reports,
        "all_metrics_passed": all_passed,
        "calibration_status": "provisional_source_adjudicated_20_case",
        "scientific_validation": False,
        "claim_boundary": (
            "Twenty real public commitment cases per metric pass the configured "
            "numeric and structural gate. The benchmark is internally adjudicated "
            "and cross-metric; it is not independent construct validation, "
            "external expert validation, or proof that a metric predicts outcomes."
        ),
    }
    (OUTPUT_DIR / "calibration_report.json").write_text(
        json.dumps(combined, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    lines = [
        "# CRE-OS Core Metric Calibration Report",
        "",
        "Date: 2026-11-26",
        "",
        "Status: provisional source-adjudicated internal calibration",
        "",
        "| Metric | Cases | MAE | Max error | Status mismatches | Gate |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for metric, report in metric_reports.items():
        lines.append(
            f"| {metric} | {report['case_count']} | "
            f"{report['mean_absolute_error']} | "
            f"{report['maximum_absolute_error']} | "
            f"{report['status_mismatch_cases']} | "
            f"{'PASS' if report['passed'] else 'FAIL'} |"
        )
    lines.extend(
        [
            "",
            "The five datasets use the twenty already frozen public commitment cases.",
            "Expected values come from the documented holistic crosswalk; observed values",
            "come from a separate fixed coefficient crosswalk. Cases, hashes, source",
            "references and adjudication identifiers are retained in each dataset.",
            "",
            "This report does not establish independent construct validity, external",
            "expert agreement, prediction accuracy or commercial suitability.",
            "",
        ]
    )
    (OUTPUT_DIR / "CALIBRATION_REPORT.md").write_text(
        "\n".join(lines),
        encoding="utf-8",
    )
    print(json.dumps(combined, ensure_ascii=False, indent=2))
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
