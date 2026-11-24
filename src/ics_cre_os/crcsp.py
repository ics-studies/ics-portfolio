from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from .models import SourceRef
from .registry import FRLS, principle_order
from .serialization import to_jsonable


class ContextKind(str, Enum):
    ROUTINE = "routine"
    DEEP_UNCERTAINTY = "deep_uncertainty"
    EMERGENCY = "emergency"


class Decision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    DEFER = "defer"
    ESCALATE = "escalate"


class ConstraintKind(str, Enum):
    REDLINE = "redline"
    EVIDENCE_GAP = "evidence_gap"


@dataclass(frozen=True)
class RedlineFinding:
    redline_id: str
    evidence_ids: tuple[str, ...]
    rationale: str

    def __post_init__(self) -> None:
        if self.redline_id not in FRLS:
            raise ValueError(f"unknown redline identifier: {self.redline_id}")
        if not self.evidence_ids:
            raise ValueError("a redline finding requires evidence")
        if not self.rationale.strip():
            raise ValueError("a redline finding requires a rationale")


@dataclass(frozen=True)
class ConstraintProof:
    """A machine-readable reason for an exclude, defer, or escalation step."""

    constraint_id: str
    kind: ConstraintKind
    decision: Decision
    rationale: str
    evidence_ids: tuple[str, ...] = ()
    missing_evidence: tuple[str, ...] = ()
    sources: tuple[SourceRef, ...] = ()

    def __post_init__(self) -> None:
        if not self.constraint_id.strip():
            raise ValueError("constraint_id is required")
        if not self.rationale.strip():
            raise ValueError("constraint rationale is required")
        if self.kind == ConstraintKind.REDLINE and not self.evidence_ids:
            raise ValueError("redline proofs require evidence IDs")
        if self.kind == ConstraintKind.EVIDENCE_GAP and not self.missing_evidence:
            raise ValueError("evidence-gap proofs require missing evidence")

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True)
class RankingProof:
    action_id: str
    rank: int
    ordered_scores: tuple[tuple[str, float], ...]

    def __post_init__(self) -> None:
        if not self.action_id.strip():
            raise ValueError("action_id is required")
        if self.rank < 1:
            raise ValueError("rank must be positive")
        if not self.ordered_scores:
            raise ValueError("ordered_scores are required")

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True)
class CandidateAction:
    action_id: str
    principle_scores: dict[str, float]
    redline_findings: tuple[RedlineFinding, ...] = ()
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
    proof: tuple[ConstraintProof, ...] = ()

    def __post_init__(self) -> None:
        if self.decision == Decision.ALLOW:
            raise ValueError("an excluded action cannot be allowed")
        if not self.reasons:
            raise ValueError("an excluded action requires reasons")
        if not self.proof:
            raise ValueError("an excluded action requires machine-readable proof")


@dataclass(frozen=True)
class CRCSPSolution:
    decision: Decision
    selected: str | None
    ranking: tuple[str, ...]
    priority: tuple[str, ...]
    excluded: tuple[ExcludedAction, ...]
    explanations: tuple[str, ...]
    ranking_proof: tuple[RankingProof, ...] = ()
    sources: tuple[SourceRef, ...] = (
        SourceRef(1, "9", "9.8"),
        SourceRef(1, "10", "10.5"),
        SourceRef(2, "21"),
    )

    def __post_init__(self) -> None:
        if len(self.excluded) != len({item.action_id for item in self.excluded}):
            raise ValueError("excluded action IDs must be unique")
        if len(self.ranking) != len(set(self.ranking)):
            raise ValueError("ranking action IDs must be unique")
        proof_order = tuple(item.action_id for item in self.ranking_proof)
        if proof_order != self.ranking:
            raise ValueError("ranking_proof must match ranking")
        if self.decision == Decision.ALLOW:
            if self.selected is None or self.ranking[0] != self.selected:
                raise ValueError(
                    "an allowed decision must select the top-ranked action"
                )
        elif self.selected is not None:
            raise ValueError("only an allowed decision may select an action")

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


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
            if action.redline_findings:
                proof = tuple(
                    ConstraintProof(
                        constraint_id=finding.redline_id,
                        kind=ConstraintKind.REDLINE,
                        decision=Decision.DENY,
                        rationale=(
                            f"{FRLS[finding.redline_id].statement}; {finding.rationale}"
                        ),
                        evidence_ids=finding.evidence_ids,
                        sources=(FRLS[finding.redline_id].source,),
                    )
                    for finding in action.redline_findings
                )
                excluded.append(
                    ExcludedAction(
                        action.action_id,
                        Decision.DENY,
                        tuple(
                            (
                                f"hard redline {finding.redline_id}: "
                                f"{FRLS[finding.redline_id].statement}; "
                                f"{finding.rationale}; "
                                f"evidence_ids={','.join(finding.evidence_ids)}"
                            )
                            for finding in action.redline_findings
                        ),
                        proof,
                    )
                )
                continue
            if action.evidence_gaps:
                decision = (
                    Decision.ESCALATE if escalate_on_evidence_gap else Decision.DEFER
                )
                proof = tuple(
                    ConstraintProof(
                        constraint_id="EVIDENCE_GAP",
                        kind=ConstraintKind.EVIDENCE_GAP,
                        decision=decision,
                        rationale="Required discharging evidence was not supplied.",
                        missing_evidence=(gap,),
                        sources=(SourceRef(2, "21"),),
                    )
                    for gap in action.evidence_gaps
                )
                excluded.append(
                    ExcludedAction(
                        action.action_id,
                        decision,
                        tuple(f"evidence gap: {gap}" for gap in action.evidence_gaps),
                        proof,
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
        ranking_proof = tuple(
            RankingProof(
                action_id=action.action_id,
                rank=index,
                ordered_scores=tuple(
                    (name, float(action.principle_scores[name])) for name in priority
                ),
            )
            for index, action in enumerate(ranked, start=1)
        )
        if not ranked:
            decisions = {item.decision for item in excluded}
            if Decision.ESCALATE in decisions:
                decision = Decision.ESCALATE
            elif Decision.DEFER in decisions:
                decision = Decision.DEFER
            else:
                decision = Decision.DENY
            return CRCSPSolution(
                decision=decision,
                selected=None,
                ranking=(),
                priority=priority,
                excluded=tuple(excluded),
                explanations=("No candidate remains after hard constraints.",),
                ranking_proof=(),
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
            ranking_proof=ranking_proof,
        )
