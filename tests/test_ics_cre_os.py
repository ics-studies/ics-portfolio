from __future__ import annotations

import json

import pytest

from ics_cre_os.metrics import (
    CDI_DIMENSIONS,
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
    evaluate_ucs_research_score,
    evaluate_ucs_structured,
    information_processing,
    rfd_delta,
)
from ics_cre_os.models import EvidenceGrade, EvidenceRecord
from ics_cre_os.registry import FRLS, GovernanceLayer, RuntimeLayer, principle_order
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
    assert FRLS["FRL-5"].statement == "禁止部署不可关闭系统"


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
    structured = evaluate_ucs_structured(dimensions)
    assert structured.score is None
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


def test_crv_uses_second_volume_subdimensions() -> None:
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
    )
    assert crv.observability == pytest.approx(0.6)
    assert crv.enforceability == pytest.approx(0.27)
    assert crv.reversibility == pytest.approx(0.4)


def test_cdi_helpers_and_weighted_score() -> None:
    assert energy_utilization(1e13) == 0.0
    assert energy_utilization(1e26) == 1.0
    assert information_processing(1e18) == 0.0
    assert information_processing(1e51) == 1.0
    assert agency_diversity([0.5, 0.5]) == 1.0
    assert agency_diversity([1.0]) == 0.0

    result = evaluate_cdi({key: 0.5 for key in CDI_DIMENSIONS})
    assert result.score == pytest.approx(0.5)
    assert result.metric == "CDI"


def test_mbcl_normalizes_and_uses_protective_gates() -> None:
    exact = evaluate_mbcl(
        MBCLAssessment(
            replication=0.1,
            impact=0.1,
            controllability=0.9,
            reversible=True,
            self_replicating=False,
        )
    )
    assert exact.level == 1
    assert 0.0 <= exact.risk_norm <= 1.0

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
    max_risk = evaluate_csia(dimensions)
    assert max_risk.risk_vector["reversibility"] == 0.0
    assert max_risk.score == pytest.approx(80.0)
    assert max_risk.level == 4

    dimensions["reversibility"] = 0.0
    worst = evaluate_csia(dimensions)
    assert worst.score == pytest.approx(100.0)
