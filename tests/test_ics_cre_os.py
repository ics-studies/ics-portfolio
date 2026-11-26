from __future__ import annotations

import json

import pytest

from ics_cre_os.measurement import METRIC_METHODS
from ics_cre_os.metrics import (
    CDI_DIMENSIONS,
    CRV_OBS_SUBDIMENSIONS,
    CSIA_DIMENSIONS,
    RFD_DIMENSIONS,
    RFD_OPERATORS,
    UCS_DIMENSIONS,
    MBCLAssessment,
    agency_diversity,
    energy_utilization,
    evaluate_cdi,
    evaluate_crv,
    evaluate_csia,
    evaluate_mbcl,
    evaluate_rfd_capacity,
    evaluate_rfd_ratio,
    evaluate_ucs_research_score,
    evaluate_ucs_structured,
    information_processing,
    rfd_delta,
)
from ics_cre_os.models import EvidenceGrade, EvidenceRecord, UncertaintyInterval
from ics_cre_os.registry import FRLS, GovernanceLayer, RuntimeLayer, principle_order
from ics_cre_os.rules import INDICATORS
from ics_cre_os.version import SemVer


def test_semver_is_strict_and_orders_prereleases() -> None:
    assert SemVer.parse("2.0.0") < SemVer.parse("2.1.0")
    assert SemVer.parse("2.1.0-alpha.1") < SemVer.parse("2.1.0")
    first_build = SemVer.parse("2.1.0+one")
    second_build = SemVer.parse("2.1.0+two")
    assert first_build == second_build
    assert hash(first_build) == hash(second_build)
    assert str(SemVer.parse("2.1.3+build.5")) == "2.1.3+build.5"
    with pytest.raises(ValueError):
        SemVer.parse("2.1.3.5")
    with pytest.raises(ValueError):
        SemVer.parse("2.1.3-alpha.01")


def test_semver_bumps() -> None:
    version = SemVer.parse("2.3.4")
    assert str(version.bump_patch()) == "2.3.5"
    assert str(version.bump_minor()) == "2.4.0"
    assert str(version.bump_major()) == "3.0.0"


def test_layer_namespaces_and_principles() -> None:
    assert GovernanceLayer.PHYSICAL_INFORMATION.value == "G0"
    assert RuntimeLayer.REDLINE_ENFORCEMENT.value == "R0"
    assert principle_order(deep_uncertainty=False) == ("RFP", "NRP", "REV")
    assert principle_order(deep_uncertainty=True) == ("REV", "RFP", "NRP")
    assert set(FRLS) == {"FRL-1", "FRL-2", "FRL-3", "FRL-4", "FRL-5"}
    assert FRLS["FRL-5"].statement == "禁止关闭回滚机制"
    assert FRLS["FRL-5"].subconditions == ("关闭能力", "回滚能力")


def test_metric_registries_do_not_drift() -> None:
    for metric_id, method in METRIC_METHODS.items():
        assert INDICATORS[metric_id].version == SemVer.parse(method.method_version)
        assert set(INDICATORS[metric_id].dimensions) == set(method.dimensions)


def test_positive_evidence_requires_source_and_confirmation() -> None:
    with pytest.raises(ValueError):
        EvidenceRecord("claim", EvidenceGrade.DOCUMENTED).validate()

    record = EvidenceRecord(
        "claim",
        EvidenceGrade.OPERATIONALLY_EVIDENCED,
        human_confirmed=False,
    )
    with pytest.raises(ValueError):
        record.validate()

    record.human_confirmed = True
    record.spans.append(type("Span", (), {"evidence_id": "e1"})())
    record.validate()


def test_ucs_default_is_structured_and_research_score_is_explicit() -> None:
    dimensions = {key: 0.5 for key in UCS_DIMENSIONS}
    interval = UncertaintyInterval(0.4, 0.6)
    structured = evaluate_ucs_structured(dimensions, interval=interval)
    assert structured.score is None
    assert structured.interval == interval
    assert structured.status == "calculated"
    assert structured.sources[0].chapter != "0"

    research = evaluate_ucs_research_score(dimensions)
    assert research.score == 5.0
    assert research.status == "experimental"
    assert "Experimental single score" in " ".join(research.warnings)
    json.dumps(research.to_dict(), ensure_ascii=False)


def test_rfd_capacity_and_delta_are_separate() -> None:
    capacity = evaluate_rfd_capacity(
        {key: 0.6 for key in RFD_DIMENSIONS},
        {key: 0.8 for key in RFD_OPERATORS},
    )
    assert capacity.metric == "RFD_capacity"
    assert capacity.score == pytest.approx(0.7)
    assert capacity.sources[1].work == "RECURSIVE_FREEDOM_LOWER"
    assert capacity.sources[1].label().startswith("RECURSIVE_FREEDOM_LOWER")
    assert rfd_delta(0.7, 0.4) == pytest.approx(-0.3)
    assert rfd_delta(0.2, 0.9) == pytest.approx(0.7)


def test_rfd_reachability_ratio_requires_recursive_layer_two() -> None:
    provisional = evaluate_rfd_ratio(
        7,
        10,
        achieved_recursion_layer=1,
    )
    assert provisional.score == pytest.approx(0.7)
    assert provisional.status == "below_recursive_layer"
    assert provisional.sources[0].work == "RECURSIVE_FREEDOM_LOWER"

    recursive = evaluate_rfd_ratio(
        7,
        10,
        achieved_recursion_layer=2,
    )
    assert recursive.status == "calculated"
    assert recursive.warnings == []


def test_crv_uses_second_volume_subdimensions() -> None:
    obs_interval = UncertaintyInterval(0.5, 0.7)
    crv = evaluate_crv(
        {
            "signal_clarity": 0.9,
            "verification_cost": 0.6,
            "time_delay": 0.3,
        },
        {
            "capability_match": 0.8,
            "incentive_alignment": 0.6,
            "external_constraints": 0.5,
            "monitoring_intensity": 0.9,
        },
        {
            "physical_reversibility": 0.4,
            "institutional_reversibility": 0.7,
            "cognitive_reversibility": 0.1,
        },
        intervals={"observability": obs_interval},
    )
    assert crv.observability == pytest.approx(0.69)
    assert crv.observability_interval == obs_interval
    assert crv.enforceability == pytest.approx(0.27)
    assert crv.reversibility == pytest.approx(0.4)

    equal_weights = {key: 1.0 / 3.0 for key in CRV_OBS_SUBDIMENSIONS}
    equal_weight_crv = evaluate_crv(
        {
            "signal_clarity": 0.9,
            "verification_cost": 0.6,
            "time_delay": 0.3,
        },
        {
            "capability_match": 0.8,
            "incentive_alignment": 0.6,
            "external_constraints": 0.5,
            "monitoring_intensity": 0.9,
        },
        {
            "physical_reversibility": 0.4,
            "institutional_reversibility": 0.7,
            "cognitive_reversibility": 0.1,
        },
        observability_weights=equal_weights,
    )
    assert equal_weight_crv.observability == pytest.approx(0.6)


def test_cdi_helpers_and_weighted_score() -> None:
    assert energy_utilization(1e13) == 0.0
    assert energy_utilization(1e26) == 1.0
    assert information_processing(1e18) == 0.0
    assert information_processing(1e51) == 1.0
    assert agency_diversity([0.5, 0.5]) == 1.0
    assert agency_diversity([1.0]) == 0.0

    interval = UncertaintyInterval(0.4, 0.6)
    result = evaluate_cdi(
        {key: 0.5 for key in CDI_DIMENSIONS},
        interval=interval,
    )
    assert result.score == pytest.approx(0.5)
    assert result.interval == interval
    assert result.metric == "CDI"


def test_mbcl_normalizes_and_uses_protective_gates() -> None:
    risk_interval = UncertaintyInterval(0.1, 0.3)
    exact = evaluate_mbcl(
        MBCLAssessment(
            replication=0.1,
            impact=0.1,
            controllability=0.9,
            reversible=True,
            self_replicating=False,
        ),
        risk_interval=risk_interval,
    )
    assert exact.level == 1
    assert 0.0 <= exact.risk_norm <= 1.0
    assert exact.risk_interval == risk_interval

    unclassified = evaluate_mbcl(
        MBCLAssessment(
            replication=0.1,
            impact=0.9,
            controllability=0.9,
            reversible=True,
            self_replicating=False,
        )
    )
    assert unclassified.status == "undetermined"
    assert unclassified.level is None
    assert unclassified.possible_levels == (1, 2)

    existential = evaluate_mbcl(
        MBCLAssessment(
            replication=0.6,
            impact=0.7,
            controllability=0.3,
            reversible=False,
            self_replicating=True,
            existential_risk=True,
        )
    )
    assert existential.level == 4

    contradictory = evaluate_mbcl(
        MBCLAssessment(
            replication=0.6,
            impact=0.6,
            controllability=0.3,
            reversible=True,
            self_replicating=True,
        )
    )
    assert contradictory.status == "contradictory"
    assert contradictory.possible_levels == ()


def test_csia_uses_declared_weights_and_reversibility_direction() -> None:
    dimensions = {key: 1.0 for key in CSIA_DIMENSIONS}
    interval = UncertaintyInterval(70.0, 90.0)
    max_risk = evaluate_csia(dimensions, interval=interval)
    assert max_risk.risk_vector["reversibility"] == 0.0
    assert max_risk.score == pytest.approx(80.0)
    assert max_risk.level == 4
    assert max_risk.interval == interval

    dimensions["reversibility"] = 0.0
    worst = evaluate_csia(dimensions)
    assert worst.score == pytest.approx(100.0)
    assert worst.existential is True


def test_csia_critical_and_existential_gates_override_low_scores() -> None:
    critical = evaluate_csia(
        {
            "scope": 0.9,
            "temporal_depth": 0.0,
            "severity": 0.1,
            "reversibility": 0.9,
            "uncertainty": 0.1,
            "cascade": 0.0,
        }
    )
    assert critical.score < 25
    assert critical.critical is True
    assert critical.level == 3

    existential = evaluate_csia(
        {
            "scope": 0.95,
            "temporal_depth": 0.0,
            "severity": 0.95,
            "reversibility": 0.05,
            "uncertainty": 0.1,
            "cascade": 0.0,
        }
    )
    assert existential.existential is True
    assert existential.level == 4
