from __future__ import annotations

import pytest

from ics_cre_os.models import SourceRef
from ics_cre_os.rules import (
    INDICATORS,
    IndicatorDescriptor,
    RuleDefinition,
    RuleRegistry,
    RuleStatus,
)
from ics_cre_os.version import SemVer


def test_rule_registry_requires_sources_and_unique_ids() -> None:
    registry = RuleRegistry()
    rule = RuleDefinition(
        "R-1",
        SemVer.parse("2.0.0"),
        RuleStatus.ACTIVE,
        "rule statement",
        (SourceRef(1, "10", "10.5"),),
    )
    registry.add(rule)
    assert registry.get("R-1") == rule
    with pytest.raises(ValueError, match="duplicate"):
        registry.add(rule)
    with pytest.raises(ValueError, match="source"):
        RuleDefinition(
            "R-2",
            SemVer.parse("2.0.0"),
            RuleStatus.ACTIVE,
            "no source",
            (),
        )


def test_all_indicators_declare_sources_and_valid_weights() -> None:
    assert set(INDICATORS) == {"UCS", "RFD", "CRV", "CDI", "MBCL", "CSIA"}
    for descriptor in INDICATORS.values():
        assert descriptor.sources
        assert descriptor.dimensions
    cdi = dict(INDICATORS["CDI"].default_weights)
    csia = dict(INDICATORS["CSIA"].default_weights)
    assert cdi["nm"] == 0.25
    assert csia["reversibility"] == 0.20


def test_indicator_weight_mismatch_is_rejected() -> None:
    with pytest.raises(ValueError, match="match"):
        IndicatorDescriptor(
            "X",
            SemVer.parse("2.0.0"),
            "vector",
            ("a", "b"),
            (("a", 1.0),),
            (SourceRef(1, "1"),),
        )
