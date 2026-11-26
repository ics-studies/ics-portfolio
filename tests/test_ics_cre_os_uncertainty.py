from __future__ import annotations

import pytest

from ics_cre_os.models import SourceRef, UncertaintyInterval
from ics_cre_os.uncertainty import (
    ScenarioValue,
    UncertaintyBudget,
    UncertaintyComponent,
    UncertaintyEnvelope,
    UncertaintyKind,
    combine_uncertainty_budget,
    enumerate_bounded_cases,
    levels_for_interval,
    product_envelope,
    weighted_sum_envelope,
)


def source() -> SourceRef:
    return SourceRef(4, "4", "4.1", "uncertainty engine")


def envelope(
    kind: UncertaintyKind,
    value: float,
    *,
    width: float = 0.1,
) -> UncertaintyEnvelope:
    lower = max(0.0, value - width)
    upper = min(1.0, value + width)
    common = {
        "kind": kind,
        "point": value,
        "interval": UncertaintyInterval(lower, upper),
        "rationale": "test uncertainty",
        "sources": (source(),),
    }
    if kind == UncertaintyKind.DEEP:
        return UncertaintyEnvelope(
            **common,
            scenarios=(
                ScenarioValue("lower", lower),
                ScenarioValue("upper", upper),
            ),
        )
    if kind == UncertaintyKind.KNIGHTIAN:
        return UncertaintyEnvelope(**common, ambiguity=0.4)
    return UncertaintyEnvelope(**common)


def test_weighted_sum_propagates_bounds_and_strongest_kind() -> None:
    aggregate = weighted_sum_envelope(
        {
            "a": envelope(UncertaintyKind.RISK, 0.4),
            "b": envelope(UncertaintyKind.KNIGHTIAN, 0.8),
        },
        {"a": 0.25, "b": 0.75},
        rationale="weighted aggregate",
    )
    assert aggregate.kind == UncertaintyKind.KNIGHTIAN
    assert aggregate.interval == UncertaintyInterval(0.6, 0.8)
    assert aggregate.ambiguity == 0.4


def test_deep_uncertainty_is_not_reduced_to_probability() -> None:
    aggregate = weighted_sum_envelope(
        {
            "a": envelope(UncertaintyKind.RISK, 0.4),
            "b": envelope(UncertaintyKind.DEEP, 0.7),
        },
        {"a": 0.5, "b": 0.5},
        rationale="deep aggregate",
    )
    assert aggregate.kind == UncertaintyKind.DEEP
    assert aggregate.samples == ()
    assert aggregate.scenarios == ()
    assert aggregate.unidentified_possibility is True

    with pytest.raises(ValueError, match="deep uncertainty"):
        UncertaintyEnvelope(
            kind=UncertaintyKind.DEEP,
            point=0.5,
            rationale="invalid probability reduction",
            sources=(source(),),
        )


def test_product_and_level_interval_helpers() -> None:
    result = product_envelope(
        {
            "a": envelope(UncertaintyKind.RISK, 0.5),
            "b": envelope(UncertaintyKind.RISK, 0.6),
        },
        rationale="product",
    )
    assert result.interval == UncertaintyInterval(0.2, 0.42)
    assert levels_for_interval(UncertaintyInterval(48.0, 76.0)) == (2, 3, 4)


def test_product_keeps_deep_scenarios_or_marks_unidentified() -> None:
    first = UncertaintyEnvelope(
        kind=UncertaintyKind.DEEP,
        point=0.5,
        interval=UncertaintyInterval(0.4, 0.6),
        scenarios=(
            ScenarioValue("low", 0.4),
            ScenarioValue("high", 0.6),
        ),
        rationale="first deep input",
        sources=(source(),),
    )
    second = UncertaintyEnvelope(
        kind=UncertaintyKind.DEEP,
        point=0.5,
        interval=UncertaintyInterval(0.4, 0.6),
        scenarios=(
            ScenarioValue("low", 0.4),
            ScenarioValue("high", 0.6),
        ),
        rationale="second deep input",
        sources=(source(),),
    )
    result = product_envelope(
        {"a": first, "b": second},
        rationale="deep product",
    )
    assert result.kind == UncertaintyKind.DEEP
    assert tuple(item.scenario_id for item in result.scenarios) == ("low", "high")
    assert result.unidentified_possibility is False


def test_bounded_case_enumeration_fails_closed_at_limit() -> None:
    first = envelope(UncertaintyKind.RISK, 0.5)
    second = envelope(UncertaintyKind.RISK, 0.5)
    cases = enumerate_bounded_cases(
        {
            "a": ((0.0, 0.5, 1.0), first),
            "b": ((0.0, 0.5, 1.0), second),
        }
    )
    assert len(cases) == 9
    with pytest.raises(ValueError, match="limit"):
        enumerate_bounded_cases(
            {
                "a": ((0.0, 0.5, 1.0), first),
                "b": ((0.0, 0.5, 1.0), second),
            },
            maximum_cases=8,
        )


def test_uncertainty_budget_uses_conservative_union() -> None:
    budget = UncertaintyBudget(
        components=(
            UncertaintyComponent(
                "measurement",
                "measurement",
                envelope(UncertaintyKind.RISK, 0.5),
            ),
            UncertaintyComponent(
                "model",
                "model",
                envelope(UncertaintyKind.KNIGHTIAN, 0.7),
            ),
        )
    )
    combined = combine_uncertainty_budget(budget)
    assert combined is not None
    assert combined.kind == UncertaintyKind.KNIGHTIAN
    assert combined.interval == UncertaintyInterval(0.4, 0.8)
    assert combined.point == 0.6
