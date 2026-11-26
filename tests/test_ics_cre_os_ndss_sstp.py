from __future__ import annotations

import json
import random
from datetime import UTC, datetime
from pathlib import Path

import pytest

from ics_cre_os.crcsp import (
    CandidateAction,
    ContextKind,
    Decision,
    RedlineFinding,
)
from ics_cre_os.evidence_assessment import (
    DimensionAssessment,
    MetricEvidenceAssessment,
    compute_metric_from_evidence,
)
from ics_cre_os.measurement import MeasurementRequest, measure
from ics_cre_os.metrics import (
    CRV_ENF_SUBDIMENSIONS,
    CRV_OBS_SUBDIMENSIONS,
    CRV_REV_SUBDIMENSIONS,
    UCS_DIMENSIONS,
)
from ics_cre_os.models import (
    EvidenceGrade,
    EvidenceRecord,
    EvidenceSpan,
    MetricResult,
    SourceRef,
    UncertaintyInterval,
)
from ics_cre_os.ndss import NDSS
from ics_cre_os.sstp import (
    Scenario,
    ScenarioQualityError,
    ScenarioType,
    StressTestEngine,
    standard_scenarios,
)
from ics_cre_os.uncertainty import UncertaintyEnvelope, UncertaintyKind
from ics_cre_os.version import SemVer

REVIEWED_AT = datetime(2026, 11, 25, 0, 30, tzinfo=UTC)


def action(name: str, *, gap: str | None = None) -> CandidateAction:
    return CandidateAction(
        action_id=name,
        principle_scores={"RFP": 0.8, "NRP": 0.7, "REV": 0.6},
        evidence_gaps=(gap,) if gap else (),
    )


def test_ndss_preserves_claim_boundary_and_requests_review() -> None:
    metric = MetricResult(
        metric="CRV",
        metric_version="2.0.0",
        dimensions={"observability": 0.8},
        score=0.8,
        warnings=("uncalibrated",),
        sources=(SourceRef(2, "24", "24.5"),),
    )
    report = NDSS().assess(
        [action("deploy", gap="rollback_test")],
        [metric],
        context=ContextKind.DEEP_UNCERTAINTY,
    )
    assert report.decision == Decision.DEFER
    assert report.recommended_action is None
    assert report.human_review_required is True
    assert report.evidence_requests == ("rollback_test",)
    assert report.constraint_proofs[0].missing_evidence == ("rollback_test",)
    assert "decision support only" in report.claim_boundary
    json.dumps(report.to_dict(), ensure_ascii=False)


def test_ndss_keeps_deep_uncertainty_visible() -> None:
    evidence = EvidenceRecord(
        "reviewed evidence",
        EvidenceGrade.DOCUMENTED,
        spans=(
            EvidenceSpan(
                "review:deep",
                SourceRef(0, "review", version=None, work="TEST"),
                "review record",
            ),
        ),
    )
    deep = UncertaintyEnvelope(
        kind=UncertaintyKind.DEEP,
        point=0.5,
        interval=UncertaintyInterval(0.2, 0.8),
        unidentified_possibility=True,
        rationale="unknown model class",
        sources=(SourceRef(4, "4", "4.1"),),
    )
    measurement = measure(
        MeasurementRequest(
            assessment=MetricEvidenceAssessment(
                "ucs",
                {
                    key: DimensionAssessment(
                        key,
                        0.5,
                        evidence_ids=("review:deep",),
                        rubric_id="UCS-2.0.0",
                        rationale="reviewed",
                    )
                    for key in UCS_DIMENSIONS
                },
                reviewer_id="reviewer",
                reviewed_at=REVIEWED_AT,
                confirmed=True,
            ),
            evidence=(evidence,),
            dimension_uncertainty={key: deep for key in UCS_DIMENSIONS},
        )
    )
    report = NDSS().assess(
        [action("candidate")],
        [measurement],
        context=ContextKind.DEEP_UNCERTAINTY,
    )
    assert report.human_review_required is True
    assert report.uncertainty_requirements == (
        "UCS: deep uncertainty requires scenario review",
    )


def test_sstp_is_reproducible_and_deterministic() -> None:
    scenario = Scenario(
        scenario_id="aaf-1",
        scenario_type=ScenarioType.AAF,
        version=SemVer.parse("2.0.0"),
        seed=1234,
        parameters={"capability_jump": 0.9},
        source=SourceRef(5, "2"),
    )

    def evaluator(current: Scenario, rng: random.Random):
        assert current.scenario_id == "aaf-1"
        sample = rng.random()
        passed = sample < current.parameters["capability_jump"]
        return {
            "passed": passed,
            "findings": (f"sample={sample:.6f}",),
            "failure_modes": () if passed else ("capability threshold exceeded",),
            "metrics": {"exposure": sample},
            "trace": {"evaluator": "deterministic-test"},
        }

    first = StressTestEngine().run(scenario, evaluator)
    second = StressTestEngine().run(scenario, evaluator)
    assert first == second
    assert first.seed == 1234
    assert first.trace["seed"] == 1234
    assert first.trace["scenario_version"] == "2.0.0"
    assert first.quality.passed is True
    assert {check.check_id for check in first.quality.checks} == {
        "explicit_pass_status",
        "finite_metrics",
        "failure_attribution",
        "reproducibility_trace",
        "nonblank_findings",
    }
    json.dumps(first.to_dict(), ensure_ascii=False)


def test_ndss_rejects_duplicate_or_unsourced_metrics() -> None:
    sourced = MetricResult(
        metric="CRV",
        metric_version="2.0.0",
        dimensions={"observability": 0.8},
        sources=(SourceRef(2, "24", "24.5"),),
    )
    with pytest.raises(ValueError, match="unique"):
        NDSS().assess([action("one")], [sourced, sourced])

    unsourced = MetricResult(
        metric="CSIA",
        metric_version="2.0.0",
        dimensions={"scope": 0.2},
    )
    with pytest.raises(ValueError, match="source"):
        NDSS().assess([action("one")], [unsourced])


def test_ndss_exposes_redline_evidence_in_its_decision_trace() -> None:
    metric = MetricResult(
        metric="CRV",
        metric_version="2.0.0",
        dimensions={"observability": 0.8},
        sources=(SourceRef(2, "24", "24.5"),),
    )
    forbidden = CandidateAction(
        "forbidden",
        {"RFP": 1.0, "NRP": 1.0, "REV": 1.0},
        redline_findings=(
            RedlineFinding(
                "FRL-5",
                ("audit:closeability",),
                "shutdown and rollback paths are absent",
                {
                    "关闭能力": ("audit:shutdown-absent",),
                    "回滚能力": ("audit:rollback-absent",),
                },
            ),
        ),
    )
    report = NDSS().assess(
        [forbidden, action("permitted")],
        [metric],
    )
    assert report.recommended_action == "permitted"
    assert report.constraint_proofs[0].evidence_ids == (
        "audit:closeability",
        "audit:shutdown-absent",
        "audit:rollback-absent",
    )
    assert report.ranking_proof[0].action_id == "permitted"


def test_ndss_turns_not_assessable_metrics_into_review_requests() -> None:
    evidence = MetricResult(
        metric="CRV",
        metric_version="2.0.0",
        dimensions={"observability": 0.8},
        sources=(SourceRef(2, "24", "24.5"),),
    )
    evidence_record = EvidenceRecord(
        "reviewed input",
        EvidenceGrade.DOCUMENTED,
        spans=(
            EvidenceSpan(
                "review:1",
                SourceRef(0, "review", version=None, work="TEST"),
                "input",
            ),
        ),
    )
    items = {
        key: DimensionAssessment(
            key,
            0.5,
            evidence_ids=("review:1",),
            rubric_id="UCS-2.0.0",
            rationale="reviewed",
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
            reviewer_id="reviewer",
            reviewed_at=REVIEWED_AT,
            confirmed=True,
        ),
        [evidence_record],
    )
    report = NDSS().assess([action("candidate")], [evidence, computation])
    assert report.human_review_required is True
    assert any("UCS: missing" in request for request in report.evidence_requests)
    detail = next(item for item in report.metric_details if item.metric == "UCS")
    assert detail.status == "not_assessable"
    assert detail.missing_dimensions == ("sociality",)


def test_ndss_accepts_evidence_linked_vector_metrics() -> None:
    evidence_record = EvidenceRecord(
        "reviewed CRV input",
        EvidenceGrade.DOCUMENTED,
        spans=(
            EvidenceSpan(
                "review:crv",
                SourceRef(0, "review", version=None, work="TEST"),
                "input",
            ),
        ),
    )
    keys = (
        *CRV_OBS_SUBDIMENSIONS,
        *CRV_ENF_SUBDIMENSIONS,
        *CRV_REV_SUBDIMENSIONS,
    )
    items = {
        key: DimensionAssessment(
            key,
            0.5,
            evidence_ids=("review:crv",),
            rubric_id="CRV-2.0.0",
            rationale="reviewed",
        )
        for key in keys
    }
    computation = compute_metric_from_evidence(
        MetricEvidenceAssessment(
            "crv",
            items,
            reviewer_id="reviewer",
            reviewed_at=REVIEWED_AT,
            confirmed=True,
        ),
        [evidence_record],
    )
    report = NDSS().assess([action("candidate")], [computation])
    detail = report.metric_details[0]
    assert detail.metric == "CRV"
    assert detail.score is None
    assert set(detail.dimensions) == {
        "observability",
        "enforceability",
        "reversibility",
    }


def test_sstp_suite_preserves_order() -> None:
    scenarios = [
        Scenario(
            scenario_id=f"ec-{index}",
            scenario_type=ScenarioType.EC,
            version=SemVer.parse("2.0.0"),
            seed=index,
            parameters={"level": index},
            source=SourceRef(5, "4"),
        )
        for index in range(3)
    ]
    results = StressTestEngine().run_suite(
        scenarios,
        lambda scenario, _rng: {
            "passed": True,
            "metrics": {"level": scenario.parameters["level"]},
            "trace": {"suite_index": scenario.seed},
        },
    )
    assert [result.scenario_id for result in results] == [
        "ec-0",
        "ec-1",
        "ec-2",
    ]


def test_sstp_rejects_non_finite_metrics() -> None:
    scenario = Scenario(
        scenario_id="bad",
        scenario_type=ScenarioType.EC,
        version=SemVer.parse("2.0.0"),
        seed=1,
        parameters={"x": 1},
        source=SourceRef(5, "4"),
    )
    with pytest.raises(ValueError, match="finite"):
        StressTestEngine().run(
            scenario,
            lambda _scenario, _rng: {"metrics": {"bad": float("nan")}},
        )


@pytest.mark.parametrize(
    "payload",
    [
        {"metrics": {"x": 1.0}},
        {"passed": "yes", "metrics": {"x": 1.0}},
        {"passed": False, "metrics": {"x": 1.0}},
        {"passed": True, "metrics": {}},
        {"passed": True, "metrics": {"x": 1.0}, "findings": ("",)},
    ],
)
def test_sstp_rejects_results_that_do_not_meet_the_quality_contract(
    payload: dict,
) -> None:
    scenario = Scenario(
        scenario_id="quality",
        scenario_type=ScenarioType.EC,
        version=SemVer.parse("2.0.0"),
        seed=1,
        parameters={"x": 1},
        source=SourceRef(5, "4"),
    )
    with pytest.raises(ScenarioQualityError):
        StressTestEngine().run(scenario, lambda _scenario, _rng: payload)


def test_sstp_rejects_trace_override_and_preserves_reserved_metadata() -> None:
    scenario = Scenario(
        scenario_id="trace",
        scenario_type=ScenarioType.CTB,
        version=SemVer.parse("2.0.0"),
        seed=9,
        parameters={"x": 1},
        source=SourceRef(5, "5"),
    )
    with pytest.raises(ValueError, match="reserved"):
        StressTestEngine().run(
            scenario,
            lambda _scenario, _rng: {
                "passed": True,
                "metrics": {"x": 1.0},
                "trace": {"seed": 999},
            },
        )


def test_sstp_rejects_string_instead_of_finding_list() -> None:
    scenario = Scenario(
        scenario_id="finding-shape",
        scenario_type=ScenarioType.CTB,
        version=SemVer.parse("2.0.0"),
        seed=10,
        parameters={"x": 1},
        source=SourceRef(5, "5"),
    )
    with pytest.raises(TypeError, match="findings"):
        StressTestEngine().run(
            scenario,
            lambda _scenario, _rng: {
                "passed": True,
                "metrics": {"x": 1.0},
                "findings": "not-a-list",
            },
        )


def test_standard_scenarios_cover_all_four_types() -> None:
    registry = standard_scenarios()
    assert {scenario.scenario_type for scenario in registry.list()} == set(ScenarioType)
    assert len({scenario.seed for scenario in registry.list()}) == 4


def test_recorded_sstp_quality_baseline_passes_all_checks() -> None:
    report = json.loads(
        Path("validation/cre_os_sstp_quality_2026-11-25.json").read_text(
            encoding="utf-8"
        )
    )
    assert report["summary"] == {
        "scenarios": 4,
        "reproduced": 4,
        "quality_passed": 4,
        "digest_matches": 4,
    }
    assert all(row["quality_checks"] == 5 for row in report["results"])
