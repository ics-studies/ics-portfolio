from __future__ import annotations

import random
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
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
        if not self.parameters:
            raise ValueError("scenario parameters are required")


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
        metrics = {
            str(key): float(value) for key, value in raw.get("metrics", {}).items()
        }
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
