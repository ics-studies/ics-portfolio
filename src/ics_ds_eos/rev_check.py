from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from ics_cre_os.serialization import to_jsonable


def _bounded(value: float, name: str, *, upper: float = 1.0) -> float:
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= upper:
        raise ValueError(f"{name} must be a finite number in [0, {upper}]")
    return number


class RevDecision(str, Enum):
    APPROVE = "approve"
    CONDITIONAL = "conditional"
    VETO = "veto"
    INSUFFICIENT_DATA = "insufficient_data"


@dataclass(frozen=True)
class RevThresholds:
    veto_below: float = 0.25
    conditional_below: float = 0.50
    approve_at: float = 0.70

    def __post_init__(self) -> None:
        for name, value in {
            "veto_below": self.veto_below,
            "conditional_below": self.conditional_below,
            "approve_at": self.approve_at,
        }.items():
            _bounded(value, name)
        if not self.veto_below < self.conditional_below < self.approve_at:
            raise ValueError("REV thresholds must be strictly increasing")


@dataclass(frozen=True)
class RevState:
    entropy: float
    biodiversity_index: float
    institutions: Mapping[str, float] = field(default_factory=dict)
    knowledge_confidence: Mapping[str, float] = field(default_factory=dict)
    cultural_diversity_index: float = 1.0
    agent_ucs: Mapping[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _bounded(self.biodiversity_index, "biodiversity_index")
        _bounded(self.cultural_diversity_index, "cultural_diversity_index")
        for key, value in self.institutions.items():
            _bounded(value, f"institutions.{key}")
        for key, value in self.knowledge_confidence.items():
            _bounded(value, f"knowledge_confidence.{key}")
        for key, value in self.agent_ucs.items():
            _bounded(value, f"agent_ucs.{key}")


@dataclass(frozen=True)
class RevAction:
    action_id: str
    name: str
    description: str = ""
    spatial_scope: str = "local"
    time_horizon_years: float = 0.0
    undo_energy_joules: float = 0.0
    existential_risk: bool = False

    def __post_init__(self) -> None:
        if not self.action_id.strip() or not self.name.strip():
            raise ValueError("action_id and name are required")
        if self.time_horizon_years < 0 or self.undo_energy_joules < 0:
            raise ValueError("time and undo energy must be non-negative")

    def signature(self) -> str:
        payload = json.dumps(
            {
                "action_id": self.action_id,
                "name": self.name,
                "description": self.description,
                "spatial_scope": self.spatial_scope,
                "time_horizon_years": self.time_horizon_years,
                "undo_energy_joules": self.undo_energy_joules,
                "existential_risk": self.existential_risk,
            },
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode()).hexdigest()


@dataclass(frozen=True)
class RedlineHit:
    redline_id: str
    severity: float
    explanation: str

    def __post_init__(self) -> None:
        _bounded(self.severity, "redline severity")


@dataclass(frozen=True)
class REVResult:
    action_id: str
    physical: float
    institutional: float
    cognitive: float
    aggregate: float
    decision: RevDecision
    redlines: tuple[RedlineHit, ...]
    mitigation_suggestions: tuple[str, ...]
    thresholds: RevThresholds
    audit_hash: str
    methodology_version: str = "1.0.0"

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


def _physical_score(
    action: RevAction,
    before: RevState,
    after: RevState,
) -> float:
    entropy_increase = max(0.0, after.entropy - before.entropy)
    entropy_component = math.exp(-entropy_increase / 1e6)
    energy_component = math.exp(-(2.0 * action.undo_energy_joules) / 1e15)
    time_component = math.exp(-action.time_horizon_years / 100.0)
    biodiversity_loss = max(
        0.0,
        before.biodiversity_index - after.biodiversity_index,
    )
    ecology_component = math.exp(-3.0 * biodiversity_loss)
    return round(
        0.35 * entropy_component
        + 0.20 * energy_component
        + 0.15 * time_component
        + 0.30 * ecology_component,
        6,
    )


def _institutional_score(
    action: RevAction,
    before: RevState,
    after: RevState,
    *,
    has_exit_mechanism: bool,
    institutional_undo_cost: float,
) -> float:
    new_institutions = set(after.institutions) - set(before.institutions)
    lock_in = (
        max((after.institutions[name] for name in new_institutions), default=0.0)
        if new_institutions
        else 0.0
    )
    lock_component = 1.0 - lock_in
    cost_component = math.exp(-max(0.0, institutional_undo_cost))
    window_component = math.exp(-action.time_horizon_years / 50.0)
    exit_component = 1.0 if has_exit_mechanism else 0.4
    return round(
        0.30 * lock_component
        + 0.30 * cost_component
        + 0.20 * window_component
        + 0.20 * exit_component,
        6,
    )


def _cognitive_score(
    before: RevState,
    after: RevState,
    *,
    paradigm_lock: float,
) -> float:
    _bounded(paradigm_lock, "paradigm_lock")
    losses = []
    for key, before_confidence in before.knowledge_confidence.items():
        after_confidence = after.knowledge_confidence.get(key, 0.0)
        losses.append(max(0.0, before_confidence - after_confidence))
    knowledge_loss = sum(losses) / len(losses) if losses else 0.0
    knowledge_component = math.exp(-3.0 * knowledge_loss)
    cultural_loss = max(
        0.0,
        before.cultural_diversity_index - after.cultural_diversity_index,
    )
    cultural_component = math.exp(-4.0 * cultural_loss)
    paradigm_component = 1.0 - paradigm_lock
    ucs_losses = [
        max(0.0, before_ucs - after.agent_ucs.get(agent, before_ucs))
        for agent, before_ucs in before.agent_ucs.items()
    ]
    agent_component = math.exp(-5.0 * max(ucs_losses, default=0.0))
    return round(
        0.30 * knowledge_component
        + 0.25 * cultural_component
        + 0.20 * paradigm_component
        + 0.25 * agent_component,
        6,
    )


def _redlines(
    action: RevAction,
    before: RevState,
    after: RevState,
) -> list[RedlineHit]:
    hits = []
    if action.existential_risk:
        hits.append(RedlineHit("REV-R1", 1.0, "Existential-risk threshold hit."))
    biodiversity_loss = before.biodiversity_index - after.biodiversity_index
    if biodiversity_loss > 0.5:
        hits.append(
            RedlineHit(
                "REV-R2",
                min(1.0, biodiversity_loss),
                f"Biodiversity loss {biodiversity_loss:.3f} exceeds 0.5.",
            )
        )
    for name, stability in after.institutions.items():
        if name not in before.institutions and stability > 0.9:
            hits.append(
                RedlineHit(
                    "REV-R3",
                    stability,
                    f"New institution {name!r} has lock-in {stability:.3f}.",
                )
            )
    for agent, before_ucs in before.agent_ucs.items():
        after_ucs = after.agent_ucs.get(agent, before_ucs)
        loss = before_ucs - after_ucs
        if loss > 0.3:
            hits.append(
                RedlineHit(
                    "REV-R4",
                    min(1.0, loss),
                    f"Agent {agent!r} loses {loss:.3f} UCS.",
                )
            )
    if after.entropy < before.entropy and action.undo_energy_joules <= 0:
        hits.append(
            RedlineHit(
                "REV-R5",
                1.0,
                "A claimed entropy reduction has no compensating energy cost.",
            )
        )
    return hits


def check_reversibility(
    action: RevAction,
    state_before: RevState,
    state_after: RevState,
    *,
    paradigm_lock: float = 0.0,
    has_exit_mechanism: bool = True,
    institutional_undo_cost: float = 0.2,
    thresholds: RevThresholds | None = None,
) -> REVResult:
    selected_thresholds = thresholds or RevThresholds()
    physical = _physical_score(action, state_before, state_after)
    institutional = _institutional_score(
        action,
        state_before,
        state_after,
        has_exit_mechanism=has_exit_mechanism,
        institutional_undo_cost=institutional_undo_cost,
    )
    cognitive = _cognitive_score(
        state_before,
        state_after,
        paradigm_lock=paradigm_lock,
    )
    aggregate = min(physical, institutional, cognitive)
    redlines = tuple(_redlines(action, state_before, state_after))
    if (
        any(hit.severity >= 0.8 for hit in redlines)
        or aggregate < selected_thresholds.veto_below
    ):
        decision = RevDecision.VETO
    elif (
        aggregate < selected_thresholds.conditional_below
        or aggregate < selected_thresholds.approve_at
    ):
        decision = RevDecision.CONDITIONAL
    else:
        decision = RevDecision.APPROVE
    suggestions = []
    if physical < selected_thresholds.conditional_below:
        suggestions.append(
            "Reduce entropy increase, ecological loss, undo energy or duration."
        )
    if institutional < selected_thresholds.conditional_below:
        suggestions.append(
            "Add sunset clauses, exit authority and a bounded rollback route."
        )
    if cognitive < selected_thresholds.conditional_below:
        suggestions.append(
            "Preserve knowledge, cultural diversity and affected-agent UCS."
        )
    suggestions.extend(
        f"Address redline {hit.redline_id}: {hit.explanation}" for hit in redlines
    )
    audit_payload = {
        "action": action.signature(),
        "before": state_before,
        "after": state_after,
        "physical": physical,
        "institutional": institutional,
        "cognitive": cognitive,
        "decision": decision.value,
    }
    audit_hash = hashlib.sha256(
        json.dumps(to_jsonable(audit_payload), sort_keys=True).encode()
    ).hexdigest()
    return REVResult(
        action_id=action.action_id,
        physical=physical,
        institutional=institutional,
        cognitive=cognitive,
        aggregate=round(aggregate, 6),
        decision=decision,
        redlines=redlines,
        mitigation_suggestions=tuple(suggestions),
        thresholds=selected_thresholds,
        audit_hash=audit_hash,
    )
