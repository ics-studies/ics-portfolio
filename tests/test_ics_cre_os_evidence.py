from __future__ import annotations

from datetime import UTC, datetime

import pytest

from ics_cre_os.evidence_assessment import (
    DimensionAssessment,
    EvidenceCatalog,
    MetricEvidenceAssessment,
    compute_metric_from_evidence,
)
from ics_cre_os.metrics import (
    CDI_DIMENSIONS,
    CRV_ENF_SUBDIMENSIONS,
    CRV_OBS_SUBDIMENSIONS,
    CRV_REV_SUBDIMENSIONS,
    CSIA_DIMENSIONS,
    RFD_DIMENSIONS,
    RFD_OPERATORS,
    UCS_DIMENSIONS,
)
from ics_cre_os.models import EvidenceGrade, EvidenceRecord, EvidenceSpan, SourceRef

REVIEWED_AT = datetime(2026, 11, 24, 8, 0, tzinfo=UTC)


def _evidence(evidence_id: str = "evidence:p1") -> EvidenceRecord:
    return EvidenceRecord(
        "The examined material supports the reviewed dimension.",
        EvidenceGrade.DOCUMENTED,
        spans=[
            EvidenceSpan(
                evidence_id,
                SourceRef(0, "external", version=None, work="reviewed-document"),
                "paragraph 1",
            )
        ],
    )


def _items(
    keys: tuple[str, ...],
    value: float | bool,
    *,
    evidence_ids: tuple[str, ...] = ("evidence:p1",),
) -> dict[str, DimensionAssessment]:
    return {
        key: DimensionAssessment(
            key=key,
            value=value,
            evidence_ids=evidence_ids,
            rubric_id="TEST-2.0.0",
            rationale="Reviewer applied the declared rubric.",
        )
        for key in keys
    }


def _assessment(
    metric: str,
    items: dict[str, DimensionAssessment],
    *,
    confirmed: bool = True,
) -> MetricEvidenceAssessment:
    return MetricEvidenceAssessment(
        metric=metric,
        items=items,
        reviewer_id="rule-based-review-2026-11-24",
        reviewed_at=REVIEWED_AT,
        confirmed=confirmed,
    )


def test_assessed_dimension_requires_evidence_and_confirmation() -> None:
    item = DimensionAssessment(
        key="time_depth",
        value=0.5,
        rubric_id="UCS-2.0.0",
        rationale="Applied the time-depth rubric.",
    )
    items = _items(UCS_DIMENSIONS, 0.5)
    items["time_depth"] = item
    assessment = _assessment("ucs", items)
    with pytest.raises(ValueError, match="require evidence"):
        assessment.validate()

    evidence_item = _items(UCS_DIMENSIONS, 0.5)["time_depth"]
    items["time_depth"] = evidence_item
    with pytest.raises(ValueError, match="explicit confirmation"):
        _assessment("ucs", items, confirmed=False).validate()


def test_evidence_catalog_rejects_unknown_and_duplicate_ids() -> None:
    catalog = EvidenceCatalog([_evidence()])
    with pytest.raises(ValueError, match="unknown evidence_id"):
        catalog.records_for(["evidence:missing"])
    with pytest.raises(ValueError, match="duplicate evidence_id"):
        EvidenceCatalog([_evidence(), _evidence()])


def test_missing_dimension_blocks_metric_and_preserves_gap() -> None:
    items = _items(UCS_DIMENSIONS, 0.5)
    items["sociality"] = DimensionAssessment(
        key="sociality",
        value=None,
        missing_evidence=("independent affected-party evidence",),
    )
    computation = compute_metric_from_evidence(
        _assessment("ucs", items),
        [_evidence()],
    )
    assert computation.status == "not_assessable"
    assert computation.result is None
    assert computation.missing_dimensions == ("sociality",)
    assert "No metric was calculated" in computation.warnings[0]


def test_complete_ucs_attaches_evidence_and_reviewer_trace() -> None:
    computation = compute_metric_from_evidence(
        _assessment("ucs", _items(UCS_DIMENSIONS, 0.5)),
        [_evidence()],
    )
    assert computation.status == "calculated"
    assert computation.result.metric == "UCS"
    assert computation.result.score is None
    assert computation.result.evidence[0].spans[0].evidence_id == "evidence:p1"
    assert computation.reviewer_id == "rule-based-review-2026-11-24"
    assert computation.reviewed_at == REVIEWED_AT
    assert computation.sources
    serialized = computation.to_dict()
    assert serialized["result"]["metric"] == "UCS"
    assert serialized["dimension_trace"][0]["rubric_id"] == "TEST-2.0.0"
    assert (
        serialized["dimension_trace"][0]["rationale"]
        == "Reviewer applied the declared rubric."
    )


@pytest.mark.parametrize(
    ("metric", "items", "expected_metric"),
    [
        ("ucs", _items(UCS_DIMENSIONS, 0.5), "UCS"),
        (
            "rfd",
            {
                **_items(RFD_DIMENSIONS, 0.5),
                **_items(RFD_OPERATORS, 0.5),
            },
            "RFD_capacity",
        ),
        (
            "crv",
            {
                **_items(CRV_OBS_SUBDIMENSIONS, 0.5),
                **_items(CRV_ENF_SUBDIMENSIONS, 0.5),
                **_items(CRV_REV_SUBDIMENSIONS, 0.5),
            },
            "CRV",
        ),
        ("cdi", _items(CDI_DIMENSIONS, 0.5), "CDI"),
        (
            "mbcl",
            {
                "replication": _items(("replication",), 0.1)["replication"],
                "impact": _items(("impact",), 0.1)["impact"],
                "controllability": _items(("controllability",), 0.9)["controllability"],
                "reversible": _items(("reversible",), True)["reversible"],
                "self_replicating": _items(("self_replicating",), False)[
                    "self_replicating"
                ],
                "partially_reversible": _items(("partially_reversible",), False)[
                    "partially_reversible"
                ],
                "existential_risk": _items(("existential_risk",), False)[
                    "existential_risk"
                ],
            },
            "MBCL",
        ),
        ("csia", _items(CSIA_DIMENSIONS, 0.4), "CSIA"),
    ],
)
def test_every_metric_family_can_be_computed_from_reviewed_evidence(
    metric: str,
    items: dict[str, DimensionAssessment],
    expected_metric: str,
) -> None:
    computation = compute_metric_from_evidence(
        _assessment(metric, items),
        [_evidence()],
    )
    assert computation.status == "calculated"
    assert computation.metric == expected_metric
    assert computation.result is not None
