from __future__ import annotations

import json

import pytest

from ics_cre_os.audit import PortableAuditRecord
from ics_cre_os.models import EvidenceGrade, EvidenceRecord, EvidenceSpan, SourceRef
from ics_ds_eos import (
    BodyType,
    CelestialBody,
    ContactDepth,
    HabitabilityClass,
    Mission,
    MissionType,
    PPGrader,
    PPLevel,
)


def body(**overrides: object) -> CelestialBody:
    payload = {
        "name": "Test Body",
        "body_type": BodyType.ROCKY_PLANET,
        "life_probability": 0.0,
        "life_probability_confidence": 0.8,
        "ecological_fragility": 0.5,
        "subsurface_ocean_probability": 0.0,
        "has_liquid_water": False,
        "habitability": HabitabilityClass.NEGLIGIBLE,
        "is_special_region": False,
        "observed_biosignatures": (),
    }
    payload.update(overrides)
    return CelestialBody(**payload)


def mission(**overrides: object) -> Mission:
    payload = {
        "mission_id": "M-1",
        "name": "Test Mission",
        "mission_type": MissionType.FLYBY,
        "contact_depth": ContactDepth.DISTANT_FLYBY,
        "bioburden_spores_per_m2": 100,
        "sterilization_level": 0.5,
        "operator": "test-operator",
    }
    payload.update(overrides)
    return Mission(**payload)


def test_clean_distant_flyby_is_pp_0() -> None:
    result = PPGrader().grade(body(), mission())
    assert result.level == PPLevel.PP_0
    assert result.cospar_category.value == "Category I"
    assert result.requires_mit_review is False
    assert result.requires_cirb_review is False
    assert "Containment facility certification" not in result.required_evidence
    assert all(rule.sources for rule in result.rule_findings)
    assert result.to_dict()["level"] == 0


def test_life_bearing_sample_return_without_bsl4_is_redline() -> None:
    result = PPGrader().grade(
        body(
            life_probability=0.2,
            ecological_fragility=0.8,
            habitability=HabitabilityClass.MODERATE,
        ),
        mission(
            mission_type=MissionType.SAMPLE_RETURN,
            contact_depth=ContactDepth.SAMPLE_RETURN,
            returns_to_earth=True,
            biosafety_level=3,
            sterilization_level=1.0,
            is_sterilized=True,
        ),
    )
    assert result.level == PPLevel.PP_8
    assert result.level.is_redline is True
    rule = next(item for item in result.rule_findings if item.rule_id == "PP-RL-3")
    assert rule.applied is True
    assert any("PP-RL-3" in warning for warning in result.warnings)


def test_special_region_landing_raises_classification() -> None:
    result = PPGrader().grade(
        body(
            life_probability=0.01,
            habitability=HabitabilityClass.LOW,
            is_special_region=True,
        ),
        mission(
            mission_type=MissionType.LANDER,
            contact_depth=ContactDepth.LANDING,
            bioburden_spores_per_m2=0,
            sterilization_level=1.0,
            is_sterilized=True,
        ),
    )
    rule = next(
        item for item in result.rule_findings if item.rule_id == "PP-SPECIAL-REGION"
    )
    assert rule.applied is True
    assert result.level >= PPLevel.PP_4


def test_deep_uncertainty_uses_precautionary_uplift() -> None:
    result = PPGrader().grade(
        body(
            life_probability=0.001,
            life_probability_confidence=0.2,
            habitability=HabitabilityClass.UNKNOWN,
        ),
        mission(),
    )
    rule = next(
        item for item in result.rule_findings if item.rule_id == "PP-DEEP-UNCERTAINTY"
    )
    assert rule.applied is True
    assert result.level >= PPLevel.PP_2


def test_high_irreversibility_triggers_pp7_floor() -> None:
    result = PPGrader(irreversibility_threshold=0.7).grade(
        body(
            life_probability=0.3,
            ecological_fragility=0.95,
            has_liquid_water=True,
            habitability=HabitabilityClass.MODERATE,
        ),
        mission(
            mission_type=MissionType.ROVER,
            contact_depth=ContactDepth.LANDING,
            bioburden_spores_per_m2=10_000,
            sterilization_level=0.0,
            contact_area_m2=1_000_000,
        ),
    )
    rule = next(
        item for item in result.rule_findings if item.rule_id == "PP-IRREVERSIBILITY"
    )
    assert rule.applied is True
    assert result.level >= PPLevel.PP_7


def test_invalid_inputs_are_rejected() -> None:
    with pytest.raises(ValueError, match="life_probability"):
        body(life_probability=1.1)
    with pytest.raises(ValueError, match="biosafety_level"):
        mission(biosafety_level=5)
    with pytest.raises(ValueError, match="requires sterilization"):
        mission(is_sterilized=True, sterilization_level=0.5)


def test_assessment_converts_to_portable_audit_record() -> None:
    result = PPGrader().grade(
        body(
            life_probability=0.01,
            habitability=HabitabilityClass.LOW,
            is_special_region=True,
        ),
        mission(
            mission_type=MissionType.LANDER,
            contact_depth=ContactDepth.LANDING,
            bioburden_spores_per_m2=0,
            sterilization_level=1.0,
            is_sterilized=True,
        ),
    )
    record = EvidenceRecord(
        "Mission and body inputs were reviewed.",
        EvidenceGrade.DOCUMENTED,
        spans=(
            EvidenceSpan(
                "mission:inputs:1",
                SourceRef(0, "mission-evidence", version=None, work="CUSTOMER"),
                "input dossier",
            ),
        ),
    )
    evidence = {
        field_name: record
        for rule in result.rule_findings
        for field_name in rule.evidence_fields
    }
    portable = result.to_core_record(evidence)
    assert isinstance(portable, PortableAuditRecord)
    assert portable.product_id == "ds-eos-pp-grader"
    assert portable.controls
    assert any(
        control.grade == EvidenceGrade.DOCUMENTED for control in portable.controls
    )
    restored = PortableAuditRecord.from_dict(portable.to_dict())
    assert restored == portable
    json.dumps(portable.to_dict(), ensure_ascii=False)


def test_unsubstantiated_inputs_remain_asserted_in_portable_record() -> None:
    result = PPGrader().grade(body(), mission())
    portable = result.to_core_record()
    assert all(control.grade == EvidenceGrade.ASSERTED for control in portable.controls)
    assert all(not control.evidence_ids for control in portable.controls)
