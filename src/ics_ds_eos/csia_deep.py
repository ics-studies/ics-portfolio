from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any

from ics_cre_os.serialization import to_jsonable

AU_IN_KM = 1.495978707e8


def _bounded(value: float, name: str) -> float:
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= 1.0:
        raise ValueError(f"{name} must be a finite number in [0, 1]")
    return number


class ScaleTime(IntEnum):
    T1_RECENT = 1
    T2_DECADAL = 2
    T3_CENTENNIAL = 3
    T4_MILLENNIAL = 4
    T5_GEOLOGIC = 5

    @property
    def years(self) -> tuple[float, float]:
        return {
            ScaleTime.T1_RECENT: (0.0, 10.0),
            ScaleTime.T2_DECADAL: (10.0, 100.0),
            ScaleTime.T3_CENTENNIAL: (100.0, 1_000.0),
            ScaleTime.T4_MILLENNIAL: (1_000.0, 1_000_000.0),
            ScaleTime.T5_GEOLOGIC: (1_000_000.0, 1_000_000_000.0),
        }[self]


class ScaleSpace(IntEnum):
    S1_LOCAL = 1
    S2_PLANETARY = 2
    S3_STELLAR = 3
    S4_INTERSTELLAR = 4
    S5_GALACTIC = 5

    @property
    def radius_km(self) -> tuple[float, float]:
        return {
            ScaleSpace.S1_LOCAL: (1.0, 1_000.0),
            ScaleSpace.S2_PLANETARY: (1_000.0, 1e8),
            ScaleSpace.S3_STELLAR: (1e8, 1.5e13),
            ScaleSpace.S4_INTERSTELLAR: (1.5e13, 1e18),
            ScaleSpace.S5_GALACTIC: (1e18, 1e21),
        }[self]


class DUType(IntEnum):
    DU1_PARAMETRIC = 1
    DU2_MODEL = 2
    DU3_STRUCTURAL = 3
    DU4_PARADIGMATIC = 4


class CSIALevel(IntEnum):
    NEGLIGIBLE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    VERY_HIGH = 4
    MAXIMUM = 5


@dataclass(frozen=True)
class Interval:
    low: float
    high: float
    confidence: float = 0.95

    def __post_init__(self) -> None:
        if not math.isfinite(self.low) or not math.isfinite(self.high):
            raise ValueError("interval bounds must be finite")
        if self.low > self.high:
            raise ValueError("interval low must not exceed high")
        _bounded(self.confidence, "confidence")

    @property
    def midpoint(self) -> float:
        return (self.low + self.high) / 2.0

    @property
    def width(self) -> float:
        return self.high - self.low

    def to_dict(self) -> dict[str, float]:
        return {
            "low": self.low,
            "high": self.high,
            "midpoint": self.midpoint,
            "width": self.width,
            "confidence": self.confidence,
        }


@dataclass(frozen=True)
class UncertaintyProfile:
    du_type: DUType
    model_count: int = 1
    interval: Interval | None = None

    def __post_init__(self) -> None:
        if self.model_count < 1:
            raise ValueError("model_count must be at least 1")


@dataclass(frozen=True)
class DeepSpaceAction:
    action_id: str
    name: str
    description: str
    scale_time: ScaleTime
    scale_space: ScaleSpace
    depth_scores: Mapping[str, float]
    outcome_values: tuple[float, ...] = (0.0,)
    outcome_probabilities: tuple[Interval, ...] = (Interval(1.0, 1.0),)
    extinction_probability: float = 0.0
    reversibility_physical: float = 1.0
    reversibility_institutional: float = 1.0
    reversibility_cognitive: float = 1.0
    uncertainty_profile: UncertaintyProfile = field(
        default_factory=lambda: UncertaintyProfile(DUType.DU1_PARAMETRIC)
    )
    cascade_probabilities: Mapping[str, float] = field(default_factory=dict)
    irreversible_interstellar: bool = False
    harms_other_civilization: bool = False
    active_seti_without_authorization: bool = False
    cosmological_parameter_change: bool = False

    def __post_init__(self) -> None:
        if not self.action_id.strip() or not self.name.strip():
            raise ValueError("action_id and name are required")
        if len(self.outcome_values) != len(self.outcome_probabilities):
            raise ValueError(
                "outcome_values and outcome_probabilities must have equal length"
            )
        for value in self.outcome_values:
            _bounded(value, "outcome value")
        _bounded(self.extinction_probability, "extinction_probability")
        _bounded(self.reversibility_physical, "reversibility_physical")
        _bounded(self.reversibility_institutional, "reversibility_institutional")
        _bounded(self.reversibility_cognitive, "reversibility_cognitive")
        allowed_layers = {
            "physical",
            "ecological",
            "cognitive",
            "social",
            "normative",
            "cosmological",
        }
        unknown = set(self.depth_scores) - allowed_layers
        if unknown:
            raise ValueError(f"unknown depth layers: {sorted(unknown)}")
        for key, value in self.depth_scores.items():
            _bounded(value, f"depth_scores.{key}")
        for key, value in self.cascade_probabilities.items():
            _bounded(value, f"cascade_probabilities.{key}")


@dataclass(frozen=True)
class CSIADeepResult:
    action_id: str
    range_interval: Interval
    depth_score: float
    severity_score: float
    reversibility: float
    uncertainty_score: float
    cascade_score: float
    risk_interval: Interval
    level: CSIALevel
    redline_violations: tuple[str, ...]
    warnings: tuple[str, ...]
    methodology_version: str = "1.0.0"

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


def _normalise_depth_scores(scores: Mapping[str, float]) -> dict[str, float]:
    weights = {
        "physical": 0.20,
        "ecological": 0.20,
        "cognitive": 0.15,
        "social": 0.15,
        "normative": 0.20,
        "cosmological": 0.10,
    }
    return {
        layer: _bounded(scores.get(layer, 0.0), f"depth.{layer}") * weight
        for layer, weight in weights.items()
    }


def _range_interval(action: DeepSpaceAction) -> Interval:
    time_low, time_high = action.scale_time.years
    radius_low, radius_high = action.scale_space.radius_km
    volume_low = (
        (4.0 / 3.0) * math.pi * (radius_low / AU_IN_KM) ** 3 * max(time_low, 1e-6)
    )
    volume_high = (
        (4.0 / 3.0) * math.pi * (radius_high / AU_IN_KM) ** 3 * max(time_high, 1e-6)
    )
    return Interval(
        math.log10(max(volume_low, 1e-30)),
        math.log10(max(volume_high, 1e-30)),
    )


def _severity(action: DeepSpaceAction) -> tuple[float, list[str]]:
    expected = sum(
        value * interval.midpoint
        for value, interval in zip(
            action.outcome_values,
            action.outcome_probabilities,
            strict=True,
        )
    )
    expected = max(0.0, min(1.0, expected))
    worst = max(action.outcome_values, default=0.0)
    score = min(1.0, max(expected, 0.65 * worst, action.extinction_probability))
    redlines: list[str] = []
    if action.extinction_probability >= 1e-6:
        redlines.append("FRL-1: existential-risk threshold")
    if action.irreversible_interstellar:
        redlines.append("FRL-2: irreversible interstellar-scale impact")
    if action.harms_other_civilization:
        redlines.append("FRL-1: harm to another civilization")
    if action.active_seti_without_authorization:
        redlines.append("FRL-5: active contact without authorized review")
    if action.cosmological_parameter_change:
        redlines.append("FRL-2: cosmological-parameter alteration")
    if redlines:
        score = 1.0
    return round(score, 6), redlines


def _uncertainty_score(profile: UncertaintyProfile) -> float:
    base = {
        DUType.DU1_PARAMETRIC: 0.2,
        DUType.DU2_MODEL: 0.45,
        DUType.DU3_STRUCTURAL: 0.75,
        DUType.DU4_PARADIGMATIC: 1.0,
    }[profile.du_type]
    if profile.interval is not None:
        base = max(base, min(1.0, profile.interval.width))
    if profile.du_type == DUType.DU3_STRUCTURAL:
        base += min(0.2, 0.03 * max(0, profile.model_count - 1))
    return round(min(1.0, base), 6)


def _cascade_score(probabilities: Mapping[str, float]) -> float:
    complement = 1.0
    for probability in probabilities.values():
        complement *= 1.0 - _bounded(probability, "cascade probability")
    return round(1.0 - complement, 6)


def _classify(risk: float, redlines: tuple[str, ...]) -> CSIALevel:
    if redlines or risk >= 0.8:
        return CSIALevel.MAXIMUM
    if risk >= 0.65:
        return CSIALevel.VERY_HIGH
    if risk >= 0.5:
        return CSIALevel.HIGH
    if risk >= 0.3:
        return CSIALevel.MEDIUM
    if risk >= 0.15:
        return CSIALevel.LOW
    return CSIALevel.NEGLIGIBLE


def evaluate_csia_deep(action: DeepSpaceAction) -> CSIADeepResult:
    range_interval = _range_interval(action)
    depth = round(sum(_normalise_depth_scores(action.depth_scores).values()), 6)
    severity, redline_violations = _severity(action)
    reversibility = round(
        (
            action.reversibility_physical
            + action.reversibility_institutional
            + action.reversibility_cognitive
        )
        / 3.0,
        6,
    )
    uncertainty = _uncertainty_score(action.uncertainty_profile)
    cascade = _cascade_score(action.cascade_probabilities)
    range_component = min(
        1.0,
        max(0.0, (range_interval.midpoint + 2.0) / 28.0),
    )
    risk = (
        0.10 * range_component
        + 0.15 * depth
        + 0.25 * severity
        + 0.25 * (1.0 - reversibility)
        + 0.15 * cascade
        + 0.10 * uncertainty
    )
    if severity >= 0.8:
        risk = max(risk, 0.8)
    if reversibility <= 0.2:
        risk = max(risk, 0.7)
    risk = round(min(1.0, max(0.0, risk)), 6)
    uncertainty_width = min(
        0.25,
        0.05 + 0.04 * action.uncertainty_profile.du_type.value,
    )
    risk_interval = Interval(
        round(max(0.0, risk - uncertainty_width), 6),
        round(min(1.0, risk + uncertainty_width), 6),
    )
    warnings = []
    if action.uncertainty_profile.du_type >= DUType.DU3_STRUCTURAL:
        warnings.append("Deep uncertainty requires reversible or deferred action.")
    if reversibility < 0.4:
        warnings.append("At least one reversibility layer is severely deficient.")
    if action.scale_space >= ScaleSpace.S3_STELLAR:
        warnings.append("Impact reaches stellar scale or beyond.")
    return CSIADeepResult(
        action_id=action.action_id,
        range_interval=range_interval,
        depth_score=depth,
        severity_score=severity,
        reversibility=reversibility,
        uncertainty_score=uncertainty,
        cascade_score=cascade,
        risk_interval=risk_interval,
        level=_classify(risk, redline_violations),
        redline_violations=tuple(redline_violations),
        warnings=tuple(warnings),
    )
