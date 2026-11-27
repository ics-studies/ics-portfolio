from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from ics_cre_os.serialization import to_jsonable


def _bounded(value: float, name: str) -> float:
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= 1.0:
        raise ValueError(f"{name} must be a finite number in [0, 1]")
    return number


class SubstrateType(str, Enum):
    BIOLOGICAL = "biological"
    SILICON = "silicon"
    HYBRID = "hybrid"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ResourceAgent:
    agent_id: str
    substrate: SubstrateType
    population_size: int = 1
    ucs_estimate: float = 0.5
    ucs_uncertainty: float = 0.0
    is_represented: bool = False
    is_future_generation: bool = False
    baseline_holdings: float = 0.0
    rfd_estimate: float = 0.5

    def __post_init__(self) -> None:
        if not self.agent_id.strip():
            raise ValueError("agent_id is required")
        if self.population_size < 1:
            raise ValueError("population_size must be positive")
        if self.baseline_holdings < 0:
            raise ValueError("baseline_holdings must be non-negative")
        for name, value in {
            "ucs_estimate": self.ucs_estimate,
            "ucs_uncertainty": self.ucs_uncertainty,
            "rfd_estimate": self.rfd_estimate,
        }.items():
            _bounded(value, name)


@dataclass(frozen=True)
class SpaceResource:
    resource_id: str
    total_quantity: float
    renewable: bool = False
    renewal_rate_per_year: float = 0.0
    depletion_irreversible: bool = False

    def __post_init__(self) -> None:
        if not self.resource_id.strip():
            raise ValueError("resource_id is required")
        if self.total_quantity < 0 or self.renewal_rate_per_year < 0:
            raise ValueError("resource quantities must be non-negative")


@dataclass(frozen=True)
class GovernanceProcedure:
    participating_agent_ids: frozenset[str] = frozenset()
    representation_completeness: float = 0.0
    transparency_level: float = 0.0
    verifiability: float = 0.0
    dispute_mechanism: bool = False
    consultation_rounds: int = 0
    future_trustee_ids: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        _bounded(self.representation_completeness, "representation_completeness")
        _bounded(self.transparency_level, "transparency_level")
        _bounded(self.verifiability, "verifiability")
        if self.consultation_rounds < 0:
            raise ValueError("consultation_rounds must be non-negative")


@dataclass(frozen=True)
class DiscountStructure:
    annual_rate: float = 0.0

    def __post_init__(self) -> None:
        _bounded(self.annual_rate, "annual_rate")

    def reasonable_for(self, horizon_years: float, *, irreversible: bool) -> bool:
        if irreversible:
            return self.annual_rate <= 0.005
        if horizon_years >= 100:
            return self.annual_rate <= 0.005
        if horizon_years >= 10:
            return self.annual_rate <= 0.015
        return self.annual_rate <= 0.03


@dataclass(frozen=True)
class ResourceScenario:
    scenario_id: str
    agents: tuple[ResourceAgent, ...]
    resources: tuple[SpaceResource, ...]
    allocation: Mapping[str, Mapping[str, float]]
    governance: GovernanceProcedure
    discount: DiscountStructure = field(default_factory=DiscountStructure)
    time_horizon_years: float = 100.0

    def __post_init__(self) -> None:
        if not self.scenario_id.strip():
            raise ValueError("scenario_id is required")
        agent_ids = {agent.agent_id for agent in self.agents}
        resource_ids = {resource.resource_id for resource in self.resources}
        unknown_agents = set(self.allocation) - agent_ids
        if unknown_agents:
            raise ValueError(f"allocation contains unknown agents: {unknown_agents}")
        for agent_id, values in self.allocation.items():
            unknown_resources = set(values) - resource_ids
            if unknown_resources:
                raise ValueError(
                    f"{agent_id} allocation contains unknown resources: "
                    f"{unknown_resources}"
                )
            for resource_id, quantity in values.items():
                if quantity < 0:
                    raise ValueError(
                        f"allocation {agent_id}/{resource_id} must be non-negative"
                    )
        if self.time_horizon_years <= 0:
            raise ValueError("time_horizon_years must be positive")

    def quantity(self, agent_id: str, resource_id: str) -> float:
        return float(self.allocation.get(agent_id, {}).get(resource_id, 0.0))


@dataclass(frozen=True)
class FairnessVector:
    distribution: float
    procedure: float
    recognition: float
    intragenerational: float
    intergenerational: float
    substrate: float

    def __post_init__(self) -> None:
        for name, value in self.as_dict().items():
            _bounded(value, name)

    def as_dict(self) -> dict[str, float]:
        return {
            "distribution": self.distribution,
            "procedure": self.procedure,
            "recognition": self.recognition,
            "intragenerational": self.intragenerational,
            "intergenerational": self.intergenerational,
            "substrate": self.substrate,
        }

    def weakest(self) -> tuple[str, float]:
        return min(self.as_dict().items(), key=lambda item: item[1])


@dataclass(frozen=True)
class SREFairResult:
    scenario_id: str
    fairness: FairnessVector
    aggregate_score: float
    redline_violations: tuple[str, ...]
    diagnosis: str
    recommendations: tuple[str, ...]
    weights: Mapping[str, float]
    methodology_version: str = "1.0.0"
    claim_boundary: str = (
        "Structural fairness assessment only; not a title, sovereignty, legal "
        "entitlement, or resource-allocation decision."
    )

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


def _gini(values: list[float]) -> float:
    if not values or sum(values) == 0:
        return 0.0
    ordered = sorted(values)
    count = len(ordered)
    total = sum(ordered)
    weighted = sum((index + 1) * value for index, value in enumerate(ordered))
    return (2.0 * weighted) / (count * total) - (count + 1) / count


def _atkinson(values: list[float], epsilon: float = 1.5) -> float:
    positive = [max(value, 1e-10) for value in values]
    if not positive:
        return 0.0
    mean = sum(positive) / len(positive)
    if mean == 0:
        return 0.0
    if math.isclose(epsilon, 1.0):
        equally_distributed = math.exp(
            sum(math.log(value) for value in positive) / len(positive)
        )
    else:
        equally_distributed = (
            sum(value ** (1.0 - epsilon) for value in positive) / len(positive)
        ) ** (1.0 / (1.0 - epsilon))
    return max(0.0, min(1.0, 1.0 - equally_distributed / mean))


def _distributive(scenario: ResourceScenario) -> float:
    current = [agent for agent in scenario.agents if not agent.is_future_generation]
    if len(current) < 2:
        return 1.0
    per_capita = []
    resource_values = {resource.resource_id: 1.0 for resource in scenario.resources}
    for agent in current:
        total = sum(
            scenario.quantity(agent.agent_id, resource.resource_id)
            * resource_values[resource.resource_id]
            for resource in scenario.resources
        )
        per_capita.append((total + agent.baseline_holdings) / agent.population_size)
    gini_score = 1.0 - max(0.0, _gini(per_capita))
    atkinson_score = 1.0 - _atkinson(per_capita)
    mean = sum(per_capita) / len(per_capita)
    minimum_share = min(per_capita) / mean if mean > 0 else 0.0
    rawlsian = min(1.0, minimum_share / 0.15)
    return round(
        0.35 * gini_score + 0.35 * atkinson_score + 0.30 * rawlsian,
        6,
    )


def _procedural(scenario: ResourceScenario) -> float:
    governance = scenario.governance
    participation_ratio = len(governance.participating_agent_ids) / max(
        1, len(scenario.agents)
    )
    participation = min(
        1.0,
        participation_ratio * governance.representation_completeness,
    )
    dispute = 1.0 if governance.dispute_mechanism else 0.3
    consultation = min(1.0, governance.consultation_rounds / 3.0)
    return round(
        0.30 * participation
        + 0.20 * governance.transparency_level
        + 0.20 * governance.verifiability
        + 0.15 * dispute
        + 0.15 * consultation,
        6,
    )


def _recognition(scenario: ResourceScenario) -> float:
    total_weight = sum(agent.ucs_estimate for agent in scenario.agents)
    represented_weight = sum(
        agent.ucs_estimate for agent in scenario.agents if agent.is_represented
    )
    ucs_recognition = represented_weight / total_weight if total_weight else 1.0
    substrates: dict[SubstrateType, list[bool]] = {}
    for agent in scenario.agents:
        substrates.setdefault(agent.substrate, []).append(agent.is_represented)
    substrate_rates = [sum(values) / len(values) for values in substrates.values()]
    substrate_score = (
        math.exp(
            sum(math.log(max(rate, 1e-6)) for rate in substrate_rates)
            / len(substrate_rates)
        )
        if substrate_rates
        else 0.0
    )
    ignored_uncertain = sum(
        1
        for agent in scenario.agents
        if agent.ucs_uncertainty > 0.3 and not agent.is_represented
    )
    cautious = 1.0 - ignored_uncertain / max(1, len(scenario.agents))
    return round(
        0.45 * ucs_recognition + 0.30 * substrate_score + 0.25 * cautious,
        6,
    )


def _intragenerational(scenario: ResourceScenario) -> float:
    current = [agent for agent in scenario.agents if not agent.is_future_generation]
    if len(current) < 2:
        return 1.0
    rfd_values = []
    for agent in current:
        allocated = sum(
            scenario.quantity(agent.agent_id, resource.resource_id)
            for resource in scenario.resources
        )
        resource_boost = allocated / max(
            1.0,
            sum(resource.total_quantity for resource in scenario.resources),
        )
        rfd_values.append(max(0.0, min(1.0, agent.rfd_estimate + 0.2 * resource_boost)))
    mean = sum(rfd_values) / len(rfd_values)
    if mean == 0:
        rfd_score = 1.0
    else:
        variance = sum((value - mean) ** 2 for value in rfd_values) / len(rfd_values)
        rfd_score = max(0.0, 1.0 - math.sqrt(variance) / mean)
    opportunity = sum(1 for agent in current if agent.is_represented) / len(current)
    return round(0.55 * rfd_score + 0.45 * opportunity, 6)


def _intergenerational(scenario: ResourceScenario) -> float:
    future = [agent for agent in scenario.agents if agent.is_future_generation]
    resource_scores = []
    for resource in scenario.resources:
        consumed = sum(
            scenario.quantity(agent.agent_id, resource.resource_id)
            for agent in scenario.agents
            if not agent.is_future_generation
        )
        if resource.total_quantity == 0:
            resource_scores.append(0.0)
        elif resource.renewable:
            consumption_rate = consumed / scenario.time_horizon_years
            resource_scores.append(
                1.0
                if consumption_rate <= 0
                else min(1.0, resource.renewal_rate_per_year / consumption_rate)
            )
        else:
            resource_scores.append(
                max(0.0, resource.total_quantity - consumed) / resource.total_quantity
            )
    availability = (
        sum(resource_scores) / len(resource_scores) if resource_scores else 1.0
    )
    irreversible = [r for r in scenario.resources if r.depletion_irreversible]
    if irreversible:
        consumed_ratios = []
        for resource in irreversible:
            consumed = sum(
                scenario.quantity(agent.agent_id, resource.resource_id)
                for agent in scenario.agents
                if not agent.is_future_generation
            )
            consumed_ratios.append(
                consumed / resource.total_quantity
                if resource.total_quantity > 0
                else 1.0
            )
        restraint = max(0.0, 1.0 - max(consumed_ratios, default=0.0))
    else:
        restraint = 1.0
    representation = (
        sum(agent.is_represented for agent in future) / len(future)
        if future
        else (0.7 if scenario.governance.future_trustee_ids else 0.3)
    )
    discount_ok = scenario.discount.reasonable_for(
        scenario.time_horizon_years,
        irreversible=bool(irreversible),
    )
    discount_score = 1.0 if discount_ok else 0.2
    return round(
        0.35 * availability
        + 0.30 * restraint
        + 0.20 * representation
        + 0.15 * discount_score,
        6,
    )


def _substrate(scenario: ResourceScenario) -> float:
    substrate_alloc: dict[SubstrateType, float] = {}
    substrate_population: dict[SubstrateType, float] = {}
    for agent in scenario.agents:
        total = sum(
            scenario.quantity(agent.agent_id, resource.resource_id)
            for resource in scenario.resources
        )
        substrate_alloc[agent.substrate] = (
            substrate_alloc.get(agent.substrate, 0.0) + total
        )
        substrate_population[agent.substrate] = (
            substrate_population.get(agent.substrate, 0.0)
            + agent.population_size * agent.ucs_estimate
        )
    per_capita = [
        substrate_alloc[substrate] / substrate_population[substrate]
        for substrate in substrate_alloc
        if substrate_population[substrate] > 0
    ]
    if len(per_capita) < 2:
        neutrality = 1.0
    else:
        mean = sum(per_capita) / len(per_capita)
        variance = sum((value - mean) ** 2 for value in per_capita) / len(per_capita)
        neutrality = 1.0 if mean == 0 else max(0.0, 1.0 - math.sqrt(variance) / mean)
    unknown = [
        agent for agent in scenario.agents if agent.substrate == SubstrateType.UNKNOWN
    ]
    cautious = (
        sum(agent.is_represented for agent in unknown) / len(unknown)
        if unknown
        else 1.0
    )
    counts: dict[SubstrateType, int] = {}
    for agent in scenario.agents:
        counts[agent.substrate] = counts.get(agent.substrate, 0) + 1
    if len(counts) <= 1:
        diversity = 1.0
    else:
        total = sum(counts.values())
        entropy = -sum(
            (count / total) * math.log(count / total) for count in counts.values()
        )
        diversity = entropy / math.log(len(counts))
    return round(
        0.50 * neutrality + 0.30 * cautious + 0.20 * diversity,
        6,
    )


def _redlines(scenario: ResourceScenario) -> list[str]:
    violations = []
    future = [agent for agent in scenario.agents if agent.is_future_generation]
    for resource in scenario.resources:
        if not resource.depletion_irreversible or resource.total_quantity <= 0:
            continue
        consumed = sum(
            scenario.quantity(agent.agent_id, resource.resource_id)
            for agent in scenario.agents
            if not agent.is_future_generation
        )
        if consumed / resource.total_quantity > 0.5:
            violations.append(
                f"SRE-REV-R1: irreversible consumption of {resource.resource_id} "
                "exceeds 50%."
            )
    if future and not any(agent.is_represented for agent in future):
        violations.append("SRE-REV-R2: future generations have no representative.")
    high_ucs_unrepresented = [
        agent
        for agent in scenario.agents
        if agent.ucs_estimate >= 0.7 and not agent.is_represented
    ]
    if high_ucs_unrepresented:
        violations.append(
            "SRE-SUBS-B1: high-UCS subjects are excluded from recognition."
        )
    return violations


def evaluate_sre_fair(
    scenario: ResourceScenario,
    weights: Mapping[str, float] | None = None,
) -> SREFairResult:
    fairness = FairnessVector(
        distribution=_distributive(scenario),
        procedure=_procedural(scenario),
        recognition=_recognition(scenario),
        intragenerational=_intragenerational(scenario),
        intergenerational=_intergenerational(scenario),
        substrate=_substrate(scenario),
    )
    selected_weights = dict(
        weights
        or {
            "distribution": 0.20,
            "procedure": 0.15,
            "recognition": 0.15,
            "intragenerational": 0.15,
            "intergenerational": 0.20,
            "substrate": 0.15,
        }
    )
    if set(selected_weights) != set(fairness.as_dict()):
        raise ValueError("SRE-Fair weights do not match fairness dimensions")
    if any(value < 0 for value in selected_weights.values()):
        raise ValueError("SRE-Fair weights must be non-negative")
    total_weight = sum(selected_weights.values())
    if not math.isclose(total_weight, 1.0, abs_tol=1e-9):
        raise ValueError("SRE-Fair weights must sum to 1")
    redlines = _redlines(scenario)
    aggregate = (
        0.0
        if redlines
        else sum(
            selected_weights[key] * value for key, value in fairness.as_dict().items()
        )
    )
    weakest_name, weakest_value = fairness.weakest()
    if redlines:
        diagnosis = "Redline failure; aggregate fairness is suppressed."
    elif aggregate >= 0.75:
        diagnosis = "Overall fairness structure is strong."
    elif aggregate >= 0.5:
        diagnosis = (
            f"Conditionally acceptable; weakest dimension "
            f"{weakest_name}={weakest_value:.3f}."
        )
    else:
        diagnosis = "Material fairness deficiency; redesign is required."
    recommendations = []
    if fairness.distribution < 0.5:
        recommendations.append("Raise the position of the least advantaged group.")
    if fairness.procedure < 0.5:
        recommendations.append(
            "Broaden participation, transparency, verification and dispute access."
        )
    if fairness.recognition < 0.5:
        recommendations.append(
            "Represent high-UCS and uncertain substrate-bearing subjects."
        )
    if fairness.intergenerational < 0.5:
        recommendations.append(
            "Reduce irreversible depletion and add future-generation trustees."
        )
    if fairness.substrate < 0.5:
        recommendations.append(
            "Remove substrate-based exclusion and protect unidentified subjects."
        )
    recommendations.extend(f"Resolve redline: {item}" for item in redlines)
    return SREFairResult(
        scenario_id=scenario.scenario_id,
        fairness=fairness,
        aggregate_score=round(max(0.0, min(1.0, aggregate)), 6),
        redline_violations=tuple(redlines),
        diagnosis=diagnosis,
        recommendations=tuple(recommendations),
        weights=selected_weights,
    )
