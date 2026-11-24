from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .models import SourceRef
from .registry import principle_order


class ContextKind(str, Enum):
    ROUTINE = "routine"
    DEEP_UNCERTAINTY = "deep_uncertainty"
    EMERGENCY = "emergency"


class Decision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    DEFER = "defer"
    ESCALATE = "escalate"


@dataclass(frozen=True)
class CandidateAction:
    action_id: str
    principle_scores: dict[str, float]
    redline_violations: tuple[str, ...] = ()
    evidence_gaps: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.action_id.strip():
            raise ValueError("action_id is required")
        if set(self.principle_scores) != {"RFP", "NRP", "REV"}:
            raise ValueError("principle_scores must contain RFP, NRP and REV")
        for name, value in self.principle_scores.items():
            if not 0.0 <= float(value) <= 1.0:
                raise ValueError(f"{name} score must be in [0,1]")


@dataclass(frozen=True)
class ExcludedAction:
    action_id: str
    decision: Decision
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class CRCSPSolution:
    decision: Decision
    selected: str | None
    ranking: tuple[str, ...]
    priority: tuple[str, ...]
    excluded: tuple[ExcludedAction, ...]
    explanations: tuple[str, ...]
    sources: tuple[SourceRef, ...] = (
        SourceRef(1, "9", "9.8"),
        SourceRef(1, "10", "10.5"),
        SourceRef(2, "21"),
    )


class CRCSPSolver:
    """Finite-action reference solver for the lexical CRE decision rule."""

    def solve(
        self,
        actions: list[CandidateAction],
        context: ContextKind = ContextKind.ROUTINE,
        *,
        escalate_on_evidence_gap: bool = False,
    ) -> CRCSPSolution:
        if not actions:
            raise ValueError("at least one candidate action is required")
        ids = [action.action_id for action in actions]
        if len(ids) != len(set(ids)):
            raise ValueError("action_id values must be unique")

        priority = principle_order(
            deep_uncertainty=context == ContextKind.DEEP_UNCERTAINTY,
            emergency=context == ContextKind.EMERGENCY,
        )
        excluded: list[ExcludedAction] = []
        feasible: list[CandidateAction] = []
        for action in actions:
            if action.redline_violations:
                excluded.append(
                    ExcludedAction(
                        action.action_id,
                        Decision.DENY,
                        tuple(
                            f"hard redline: {redline}"
                            for redline in action.redline_violations
                        ),
                    )
                )
                continue
            if action.evidence_gaps:
                decision = (
                    Decision.ESCALATE if escalate_on_evidence_gap else Decision.DEFER
                )
                excluded.append(
                    ExcludedAction(
                        action.action_id,
                        decision,
                        tuple(f"evidence gap: {gap}" for gap in action.evidence_gaps),
                    )
                )
                continue
            feasible.append(action)

        ranked = sorted(
            feasible,
            key=lambda action: tuple(
                -action.principle_scores[name] for name in priority
            ),
        )
        ranking = tuple(action.action_id for action in ranked)
        if not ranked:
            return CRCSPSolution(
                decision=Decision.DENY,
                selected=None,
                ranking=(),
                priority=priority,
                excluded=tuple(excluded),
                explanations=("No candidate remains after hard constraints.",),
            )

        selected = ranked[0]
        return CRCSPSolution(
            decision=Decision.ALLOW,
            selected=selected.action_id,
            ranking=ranking,
            priority=priority,
            excluded=tuple(excluded),
            explanations=(
                f"Context={context.value}",
                "Priority order=" + " > ".join(priority),
                "Selected action=" + selected.action_id,
            ),
        )
