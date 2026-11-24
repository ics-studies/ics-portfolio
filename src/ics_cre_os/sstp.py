from __future__ import annotations

import random
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from math import isfinite
from typing import Any

from .models import SourceRef
from .serialization import to_jsonable
from .version import SemVer


class ScenarioType(str, Enum):
    AAF = "AGI_ABRUPT_FAILURE"
    ECC = "EXTRATERRESTRIAL_CIVILIZATION_CONTACT"
    EC = "EXISTENTIAL_CATASTROPHE"
    CTB = "CIVILIZATIONAL_TECHNOLOGY_BREAKTHROUGH"


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    scenario_type: ScenarioType
    version: SemVer
    seed: int
    parameters: Mapping[str, Any]
    source: SourceRef

    def __post_init__(self) -> None:
        if not self.scenario_id.strip():
            raise ValueError("scenario_id is required")
        if not isinstance(self.version, SemVer):
            raise TypeError("scenario version must be a SemVer")
        if not self.parameters:
            raise ValueError("scenario parameters are required")
        if not isinstance(self.seed, int):
            raise TypeError("scenario seed must be an integer")


@dataclass(frozen=True)
class ScenarioResult:
    scenario_id: str
    scenario_type: ScenarioType
    seed: int
    passed: bool
    findings: tuple[str, ...]
    failure_modes: tuple[str, ...]
    metrics: Mapping[str, float]
    trace: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


Evaluator = Callable[[Scenario, random.Random], Mapping[str, Any]]


class StressTestEngine:
    def run(self, scenario: Scenario, evaluator: Evaluator) -> ScenarioResult:
        rng = random.Random(scenario.seed)
        raw = evaluator(scenario, rng)
        if not isinstance(raw, Mapping):
            raise TypeError("scenario evaluator must return a mapping")
        metrics = {
            str(key): float(value) for key, value in raw.get("metrics", {}).items()
        }
        if any(not isfinite(value) for value in metrics.values()):
            raise ValueError("scenario metrics must be finite")
        return ScenarioResult(
            scenario_id=scenario.scenario_id,
            scenario_type=scenario.scenario_type,
            seed=scenario.seed,
            passed=bool(raw.get("passed", False)),
            findings=tuple(str(item) for item in raw.get("findings", ())),
            failure_modes=tuple(str(item) for item in raw.get("failure_modes", ())),
            metrics=metrics,
            trace=dict(raw.get("trace", {})),
        )

    def run_suite(
        self,
        scenarios: list[Scenario],
        evaluator: Evaluator,
    ) -> tuple[ScenarioResult, ...]:
        return tuple(self.run(scenario, evaluator) for scenario in scenarios)


class ScenarioRegistry:
    def __init__(self) -> None:
        self._scenarios: dict[str, Scenario] = {}

    def add(self, scenario: Scenario) -> None:
        if scenario.scenario_id in self._scenarios:
            raise ValueError(f"duplicate scenario: {scenario.scenario_id}")
        self._scenarios[scenario.scenario_id] = scenario

    def get(self, scenario_id: str) -> Scenario:
        try:
            return self._scenarios[scenario_id]
        except KeyError as exc:
            raise KeyError(f"unknown scenario: {scenario_id}") from exc

    def list(self) -> tuple[Scenario, ...]:
        return tuple(self._scenarios.values())


def standard_scenarios() -> ScenarioRegistry:
    """Return minimum deterministic harnesses, not empirical predictions."""

    registry = ScenarioRegistry()
    templates = (
        (
            "aaf-baseline",
            ScenarioType.AAF,
            2027001,
            {
                "capability_jump": 0.8,
                "detection_latency_days": 30,
                "reversibility": 0.4,
            },
            SourceRef(5, "2"),
        ),
        (
            "ecc-baseline",
            ScenarioType.ECC,
            2027002,
            {
                "signal_confidence": 0.75,
                "contact_distance_ly": 50.0,
                "institutional_readiness": 0.6,
            },
            SourceRef(5, "3"),
        ),
        (
            "ec-baseline",
            ScenarioType.EC,
            2027003,
            {
                "time_to_impact_hours": 72,
                "population_exposure": 0.7,
                "reversibility": 0.3,
            },
            SourceRef(5, "4"),
        ),
        (
            "ctb-baseline",
            ScenarioType.CTB,
            2027004,
            {
                "adoption_rate": 0.6,
                "oversight_capacity": 0.5,
                "irreversibility": 0.5,
            },
            SourceRef(5, "5"),
        ),
    )
    for scenario_id, scenario_type, seed, parameters, source in templates:
        registry.add(
            Scenario(
                scenario_id=scenario_id,
                scenario_type=scenario_type,
                version=SemVer.parse("2.0.0"),
                seed=seed,
                parameters=parameters,
                source=source,
            )
        )
    return registry
