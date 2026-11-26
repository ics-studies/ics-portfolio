from __future__ import annotations

from datetime import UTC, datetime

import pytest

from ics_cre_os.evidence_assessment import (
    DimensionAssessment,
    MetricEvidenceAssessment,
)
from ics_cre_os.measurement import METRIC_METHODS, MeasurementRequest, measure
from ics_cre_os.metrics import (
    CRV_ENF_SUBDIMENSIONS,
    CRV_OBS_SUBDIMENSIONS,
    CRV_REV_SUBDIMENSIONS,
    UCS_DIMENSIONS,
    UCS_RESEARCH_WEIGHTS,
)
from ics_cre_os.models import (
    EvidenceGrade,
    EvidenceRecord,
    EvidenceSpan,
    SourceRef,
    UncertaintyInterval,
)
from ics_cre_os.uncertainty import UncertaintyEnvelope, UncertaintyKind

NOW = datetime(2026, 11, 25, 3, 0, tzinfo=UTC)


def evidence() -> EvidenceRecord:
    return EvidenceRecord(
        "Reviewed source evidence",
        EvidenceGrade.DOCUMENTED,
        spans=(
            EvidenceSpan(
                "review:1",
                SourceRef(0, "review", version=None, work="TEST"),
                "review record",
            ),
        ),
    )


def risk(value: float, *, width: float = 0.05) -> UncertaintyEnvelope:
    return UncertaintyEnvelope(
        kind=UncertaintyKind.RISK,
        point=value,
        interval=UncertaintyInterval(
            max(0.0, value - width),
            min(1.0, value + width),
        ),
        rationale="reviewer interval",
        sources=(SourceRef(4, "4", "4.1"),),
    )


def assessment(
    metric: str,
    keys: tuple[str, ...],
    *,
    value: float | bool = 0.5,
    missing: str | None = None,
) -> MetricEvidenceAssessment:
    items = {
        key: DimensionAssessment(
            key,
            None if key == missing else value,
            evidence_ids=("review:1",) if key != missing else (),
            rubric_id=f"{metric.upper()}-2.0.0" if key != missing else "",
            rationale="reviewer applied rubric" if key != missing else "",
            missing_evidence=(key,) if key == missing else (),
        )
        for key in keys
    }
    return MetricEvidenceAssessment(
        metric,
        items,
        reviewer_id="reviewer",
        reviewed_at=NOW,
        confirmed=True,
    )


def test_method_registry_uses_source_aligned_names() -> None:
    assert METRIC_METHODS["UCS"].label == "Universal Consciousness Scale"
    assert METRIC_METHODS["RFD"].label == "Recursive Freedom Degree"
    assert METRIC_METHODS["CRV"].label == "Commitment Reversibility and Verifiability"
    assert METRIC_METHODS["MBCL"].label == ("Memetic Biosafety Containment Level")
    assert METRIC_METHODS["CSIA"].label == "Cosmic-Scale Impact Assessment"


def test_ucs_default_is_vector_only_and_research_score_is_explicit() -> None:
    record = evidence()
    ucs_assessment = assessment("ucs", UCS_DIMENSIONS)
    request = MeasurementRequest(
        assessment=ucs_assessment,
        evidence=(record,),
        dimension_uncertainty={key: risk(0.5) for key in UCS_DIMENSIONS},
    )
    result = measure(request)
    assert result.status == "calculated"
    assert result.primary["score"] is None
    assert set(result.primary["vector"]) == set(UCS_DIMENSIONS)
    assert result.interval is None
    assert set(result.component_intervals) == set(UCS_DIMENSIONS)
    assert result.audit is not None
    assert len(result.audit.input_sha256) == 64

    research = measure(
        MeasurementRequest(
            assessment=ucs_assessment,
            evidence=(record,),
            dimension_uncertainty={key: risk(0.5) for key in UCS_DIMENSIONS},
            weights={"ucs": UCS_RESEARCH_WEIGHTS},
            research_mode=True,
        )
    )
    assert research.primary["score"] == pytest.approx(5.0)
    assert research.interval is not None
    assert research.interval.interval == UncertaintyInterval(4.5, 5.5)


def test_crv_measurement_returns_component_intervals() -> None:
    keys = (
        *CRV_OBS_SUBDIMENSIONS,
        *CRV_ENF_SUBDIMENSIONS,
        *CRV_REV_SUBDIMENSIONS,
    )
    result = measure(
        MeasurementRequest(
            assessment=assessment("crv", keys),
            evidence=(evidence(),),
            dimension_uncertainty={key: risk(0.5) for key in keys},
        )
    )
    assert set(result.component_intervals) == {
        "observability",
        "enforceability",
        "reversibility",
    }
    assert result.interval is None
    assert set(result.primary) == {
        "observability",
        "enforceability",
        "reversibility",
    }


def test_missing_evidence_fails_closed_before_uncertainty_calculation() -> None:
    result = measure(
        MeasurementRequest(
            assessment=assessment(
                "ucs",
                UCS_DIMENSIONS,
                missing="sociality",
            ),
            evidence=(evidence(),),
            dimension_uncertainty={},
        )
    )
    assert result.status == "not_assessable"
    assert result.missing_dimensions == ("sociality",)
    assert result.primary == {}
    assert result.audit is None


def test_mbcl_uncertainty_preserves_protective_gate_levels() -> None:
    values = {
        "replication": 0.1,
        "impact": 0.1,
        "controllability": 0.9,
        "reversible": False,
        "self_replicating": False,
        "partially_reversible": False,
        "existential_risk": False,
    }
    items = {
        key: DimensionAssessment(
            key,
            value,
            evidence_ids=("review:1",),
            rubric_id="MBCL-2.0.0",
            rationale="reviewed",
        )
        for key, value in values.items()
    }
    result = measure(
        MeasurementRequest(
            assessment=MetricEvidenceAssessment(
                "mbcl",
                items,
                reviewer_id="reviewer",
                reviewed_at=NOW,
                confirmed=True,
            ),
            evidence=(evidence(),),
            dimension_uncertainty={
                key: risk(float(values[key]))
                for key in ("replication", "impact", "controllability")
            },
        )
    )
    assert result.primary["level"] is None
    assert result.possible_levels == (2, 3, 4)


def test_research_mode_is_restricted_to_ucs() -> None:
    keys = (
        *CRV_OBS_SUBDIMENSIONS,
        *CRV_ENF_SUBDIMENSIONS,
        *CRV_REV_SUBDIMENSIONS,
    )
    with pytest.raises(ValueError, match="only defined for experimental UCS"):
        measure(
            MeasurementRequest(
                assessment=assessment("crv", keys),
                evidence=(evidence(),),
                dimension_uncertainty={key: risk(0.5) for key in keys},
                research_mode=True,
            )
        )
