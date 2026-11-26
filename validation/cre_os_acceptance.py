from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from esg_commitment_audit.api import audit_bytes, audit_revisability_bytes
from esg_commitment_audit.core_bridge import commitment_to_core, revisability_to_core
from ics_cre_os.api import app
from ics_cre_os.calibration import (
    CalibrationCase,
    CalibrationOrigin,
    CalibrationPolicy,
    evaluate_calibration,
)
from ics_cre_os.crcsp import (
    CandidateAction,
    ConstraintOperator,
    ConstraintRule,
    CRCSPSolver,
    Decision,
)
from ics_cre_os.crv_observation import observe_crv
from ics_cre_os.evidence_assessment import (
    DimensionAssessment,
    MetricEvidenceAssessment,
    compute_metric_from_evidence,
)
from ics_cre_os.measurement import MeasurementRequest, measure
from ics_cre_os.metrics import UCS_DIMENSIONS
from ics_cre_os.models import (
    EvidenceGrade,
    EvidenceRecord,
    EvidenceSpan,
    SourceRef,
    UncertaintyInterval,
)
from ics_cre_os.sstp import StressTestEngine, standard_scenarios
from ics_cre_os.uncertainty import (
    ScenarioValue,
    UncertaintyEnvelope,
    UncertaintyKind,
    weighted_sum_envelope,
)
from ics_cre_os.version import SemVer
from ics_cre_os.vgt import (
    ApprovalRecord,
    ArtifactDependency,
    ChangeKind,
    DependencyRelation,
    VersionDependencyGraph,
    VersionEntry,
    VersionRegistry,
)
from ics_ds_eos import (
    BodyType,
    CelestialBody,
    ContactDepth,
    HabitabilityClass,
    Mission,
    MissionType,
    PPGrader,
)

NOW = datetime(2026, 11, 25, 2, 0, tzinfo=UTC)


def _evidence_record() -> EvidenceRecord:
    return EvidenceRecord(
        "Acceptance-test evidence",
        EvidenceGrade.DOCUMENTED,
        spans=(
            EvidenceSpan(
                "acceptance:1",
                SourceRef(0, "acceptance", version=None, work="TEST"),
                "input",
            ),
        ),
    )


def _evidence_gate() -> dict[str, Any]:
    items = {
        key: DimensionAssessment(
            key,
            0.5,
            evidence_ids=("acceptance:1",),
            rubric_id="UCS-2.0.0",
            rationale="acceptance review",
        )
        for key in UCS_DIMENSIONS
    }
    items["sociality"] = DimensionAssessment(
        "sociality",
        None,
        missing_evidence=("affected-party evidence",),
    )
    computation = compute_metric_from_evidence(
        MetricEvidenceAssessment(
            "ucs",
            items,
            reviewer_id="acceptance-reviewer",
            reviewed_at=NOW,
            confirmed=True,
        ),
        [_evidence_record()],
    )
    assert computation.status == "not_assessable"
    assert computation.missing_dimensions == ("sociality",)
    return {"missing_dimensions": list(computation.missing_dimensions)}


def _measurement_kernel() -> dict[str, Any]:
    evidence_record = _evidence_record()
    uncertainty = UncertaintyEnvelope(
        kind=UncertaintyKind.RISK,
        point=0.5,
        interval=UncertaintyInterval(0.45, 0.55),
        rationale="acceptance interval",
        sources=(SourceRef(4, "4", "4.1"),),
    )
    items = {
        key: DimensionAssessment(
            key,
            0.5,
            evidence_ids=("acceptance:1",),
            rubric_id="UCS-2.0.0",
            rationale="acceptance review",
        )
        for key in UCS_DIMENSIONS
    }
    result = measure(
        MeasurementRequest(
            assessment=MetricEvidenceAssessment(
                "ucs",
                items,
                reviewer_id="acceptance-reviewer",
                reviewed_at=NOW,
                confirmed=True,
            ),
            evidence=(evidence_record,),
            dimension_uncertainty={key: uncertainty for key in UCS_DIMENSIONS},
        )
    )
    assert result.status == "calculated"
    assert result.primary["score"] is None
    assert result.audit is not None
    return {
        "metric": result.metric_id,
        "audit_sha256": result.audit.input_sha256,
    }


def _uncertainty_engine() -> dict[str, Any]:
    source = SourceRef(4, "4", "4.1")
    risk = UncertaintyEnvelope(
        kind=UncertaintyKind.RISK,
        point=0.4,
        interval=UncertaintyInterval(0.3, 0.5),
        rationale="known risk interval",
        sources=(source,),
    )
    deep = UncertaintyEnvelope(
        kind=UncertaintyKind.DEEP,
        point=0.7,
        interval=UncertaintyInterval(0.6, 0.8),
        scenarios=(
            ScenarioValue("low", 0.6),
            ScenarioValue("high", 0.8),
        ),
        rationale="deep scenario set",
        sources=(source,),
    )
    aggregate = weighted_sum_envelope(
        {"risk": risk, "deep": deep},
        {"risk": 0.5, "deep": 0.5},
        rationale="acceptance propagation",
    )
    assert aggregate.kind == UncertaintyKind.DEEP
    assert aggregate.samples == ()
    return {
        "kind": aggregate.kind.value,
        "unidentified_possibility": aggregate.unidentified_possibility,
    }


def _constraints() -> dict[str, Any]:
    rule = ConstraintRule(
        "ROLLBACK-DRILL",
        "attributes.rollback_verified",
        ConstraintOperator.EQUALS,
        True,
        Decision.DEFER,
        "Verified rollback evidence is required.",
        (SourceRef(1, "10", "10.5"),),
        evidence_field="attributes.rollback_evidence_ids",
        required_evidence=("Dated rollback drill",),
    )
    action = CandidateAction(
        "candidate",
        {"RFP": 0.8, "NRP": 0.8, "REV": 0.8},
        attributes={
            "rollback_verified": False,
            "rollback_evidence_ids": ["acceptance:rollback"],
        },
    )
    result = CRCSPSolver().solve([action], constraints=[rule])
    assert result.decision == Decision.DEFER
    assert result.constraint_evaluations[0].action_id == "candidate"
    return {"proofs": len(result.excluded[0].proof)}


def _crv_observation() -> dict[str, Any]:
    observation = observe_crv(
        "acceptance-crv",
        (
            "The provider must monitor the system continuously, retain records, "
            "publish annual reports and report incidents without undue delay. "
            "The regulator may impose penalties for non-compliance."
        ),
        domain="AI",
    )
    assert observation.status == "calculated"
    assert observation.dimensions["monitoring_intensity"] >= 0.5
    assert observation.dimensions["external_constraints"] >= 0.4
    return {
        "method": observation.method_version,
        "dimensions": len(observation.dimensions),
    }


def _ndss_api() -> dict[str, Any]:
    request = {
        "actions": [
            {
                "action_id": "permitted",
                "principle_scores": {"RFP": 0.7, "NRP": 0.7, "REV": 0.9},
                "attributes": {"review_complete": True},
            },
            {
                "action_id": "forbidden",
                "principle_scores": {"RFP": 1.0, "NRP": 1.0, "REV": 1.0},
                "redline_findings": [
                    {
                        "redline_id": "FRL-5",
                        "evidence_ids": ["acceptance:design"],
                        "rationale": "Shutdown and rollback paths are absent.",
                        "condition_evidence": {
                            "关闭能力": ["acceptance:no-shutdown"],
                            "回滚能力": ["acceptance:no-rollback"],
                        },
                    }
                ],
            },
        ],
        "metrics": [
            {
                "metric": "CRV",
                "metric_version": "2.0.0",
                "dimensions": {"observability": 0.7},
                "sources": [{"volume": 2, "chapter": "24"}],
            }
        ],
        "constraints": [
            {
                "constraint_id": "REVIEW",
                "field": "attributes.review_complete",
                "operator": "equals",
                "expected": True,
                "effect": "defer",
                "rationale": "Review is required.",
                "sources": [{"volume": 1, "chapter": "10"}],
            }
        ],
    }
    response = TestClient(app).post("/v1/decisions", json=request)
    assert response.status_code == 200
    payload = response.json()
    assert payload["recommended_action"] == "permitted"
    return {
        "recommended_action": payload["recommended_action"],
        "proofs": len(payload["constraint_proofs"]),
    }


def _sstp() -> dict[str, Any]:
    def evaluator(scenario, rng):
        sample = rng.random()
        passed = sample < 0.5
        return {
            "passed": passed,
            "findings": (f"sample={sample:.12f}",),
            "failure_modes": () if passed else ("threshold exceeded",),
            "metrics": {"sample": sample},
            "trace": {"evaluator": "acceptance"},
        }

    results = [
        StressTestEngine().run(scenario, evaluator)
        for scenario in standard_scenarios().list()
    ]
    assert all(result.quality.passed for result in results)
    return {"scenarios": len(results), "quality_passed": len(results)}


def _vgt() -> dict[str, Any]:
    main = VersionRegistry()
    main.add(
        VersionEntry(
            version=SemVer.parse("2.0.0"),
            snapshot_hash="root",
            change_kind=ChangeKind.MAJOR,
            rationale="root",
            actor="author",
            approved_by="author",
            sources=(SourceRef(1, "10"),),
        )
    )
    branch = main.branch_from("2.0.0")
    branch.add(
        VersionEntry(
            version=SemVer.parse("2.0.1"),
            snapshot_hash="branch",
            change_kind=ChangeKind.PATCH,
            rationale="branch",
            actor="author",
            approved_by="author",
            parents=(SemVer.parse("2.0.0"),),
            sources=(SourceRef(1, "10"),),
        )
    )
    main.add(
        VersionEntry(
            version=SemVer.parse("2.1.0"),
            snapshot_hash="main",
            change_kind=ChangeKind.MINOR,
            rationale="main",
            actor="author",
            approved_by="author",
            parents=(SemVer.parse("2.0.0"),),
            sources=(SourceRef(1, "10"),),
        )
    )
    graph = VersionDependencyGraph()
    graph.add_dependency(
        ArtifactDependency("api", "schema", DependencyRelation.REQUIRES)
    )
    impact = graph.analyze(["schema"])
    merged = main.merge(
        branch.latest,
        source_branch="acceptance/fix",
        snapshot_hash="merged",
        rationale="acceptance merge",
        actor="release-engineer",
        change_kind=ChangeKind.PATCH,
        approval=ApprovalRecord("governance", "approval:acceptance", NOW),
        impact=impact,
    )
    assert str(merged.entry.version) == "2.1.1"
    assert main.impact_for("2.1.1") == impact
    return {"merged_version": str(merged.entry.version)}


def _product_contract() -> dict[str, Any]:
    ai_path = Path("examples/revisability_strong_policy.md")
    esg_path = Path("examples/strong_commitment.txt")
    records = (
        revisability_to_core(
            audit_revisability_bytes(ai_path.read_bytes(), ai_path.name)
        ),
        commitment_to_core(audit_bytes(esg_path.read_bytes(), esg_path.name)),
        PPGrader()
        .grade(
            CelestialBody(
                "acceptance-body",
                BodyType.ROCKY_PLANET,
                life_probability=0.0,
                life_probability_confidence=0.8,
                habitability=HabitabilityClass.NEGLIGIBLE,
                has_liquid_water=False,
            ),
            Mission(
                "acceptance-mission",
                "Distant flyby",
                MissionType.FLYBY,
                ContactDepth.DISTANT_FLYBY,
                operator="acceptance",
            ),
        )
        .to_core_record(),
    )
    assert len({record.product_id for record in records}) == 3
    assert all(record.schema_version == "1.0.0" for record in records)
    return {"product_ids": [record.product_id for record in records]}


def _calibration_gate() -> dict[str, Any]:
    case = CalibrationCase(
        case_id="synthetic",
        metric="CSIA",
        metric_version="2.0.0",
        input_sha256="hash",
        expected={"severity": 0.5},
        observed={"severity": 0.5},
        expected_status="calculated",
        observed_status="calculated",
        origin=CalibrationOrigin.SYNTHETIC,
        reviewer_id="acceptance",
        reviewed_at=NOW,
        adjudication_ref="review:acceptance",
        human_overturned=True,
    )
    report = evaluate_calibration(
        [case],
        CalibrationPolicy(minimum_cases=1, minimum_overturn_records=1),
    )
    assert report.passed is False
    assert report.gate_checks["synthetic_data_excluded"] is False
    return {"passed": report.passed, "fail_closed": True}


CHECKS: tuple[tuple[str, Callable[[], dict[str, Any]]], ...] = (
    ("evidence_gate", _evidence_gate),
    ("measurement_kernel", _measurement_kernel),
    ("uncertainty_engine", _uncertainty_engine),
    ("crv_observation", _crv_observation),
    ("generic_constraints", _constraints),
    ("ndss_api", _ndss_api),
    ("sstp_quality", _sstp),
    ("vgt_branch_merge", _vgt),
    ("three_product_contract", _product_contract),
    ("calibration_fail_closed", _calibration_gate),
)


def run_acceptance() -> dict[str, Any]:
    results = []
    for name, operation in CHECKS:
        started = time.perf_counter()
        try:
            details = operation()
            status = "passed"
            error = None
        except Exception as exc:  # noqa: BLE001 - acceptance must retain failures.
            details = {}
            status = "failed"
            error = f"{type(exc).__name__}: {exc}"
        results.append(
            {
                "check": name,
                "status": status,
                "elapsed_seconds": round(time.perf_counter() - started, 6),
                "details": details,
                "error": error,
            }
        )
    return {
        "acceptance": "ics_cre_os_internal_shared_core",
        "date": date.today().isoformat(),
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
        },
        "summary": {
            "checks": len(results),
            "passed": sum(item["status"] == "passed" for item in results),
            "failed": sum(item["status"] == "failed" for item in results),
        },
        "results": results,
        "claim_boundary": (
            "Internal interface acceptance only. The separate provisional "
            "twenty-case benchmarks do not establish independent construct "
            "validity, external expert review, customer acceptance, "
            "public-service security, or permission to publish."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = run_acceptance()
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    raise SystemExit(0 if report["summary"]["failed"] == 0 else 1)


if __name__ == "__main__":
    main()
