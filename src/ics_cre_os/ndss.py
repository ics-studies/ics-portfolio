from __future__ import annotations

from dataclasses import dataclass

from .crcsp import (
    CandidateAction,
    ConstraintProof,
    ContextKind,
    CRCSPSolver,
    Decision,
    RankingProof,
)
from .models import MetricResult, SourceRef
from .serialization import to_jsonable


@dataclass(frozen=True)
class DecisionBrief:
    decision: Decision
    recommended_action: str | None
    alternatives: tuple[str, ...]
    priority: tuple[str, ...]
    excluded_actions: tuple[str, ...]
    constraint_proofs: tuple[ConstraintProof, ...]
    ranking_proof: tuple[RankingProof, ...]
    metric_summary: dict[str, float | None]
    evidence_requests: tuple[str, ...]
    warnings: tuple[str, ...]
    human_review_required: bool
    claim_boundary: str
    sources: tuple[SourceRef, ...]

    def to_dict(self) -> dict[str, object]:
        return to_jsonable(self)


class NDSS:
    """Report builder for structured decision support."""

    def __init__(self, solver: CRCSPSolver | None = None) -> None:
        self.solver = solver or CRCSPSolver()

    def assess(
        self,
        actions: list[CandidateAction],
        metrics: list[MetricResult],
        *,
        context: ContextKind = ContextKind.ROUTINE,
        escalate_on_evidence_gap: bool = False,
    ) -> DecisionBrief:
        metric_names = [metric.metric for metric in metrics]
        if len(metric_names) != len(set(metric_names)):
            raise ValueError("metric names must be unique")
        if any(not metric.sources for metric in metrics):
            raise ValueError("every metric input must include at least one source")
        solution = self.solver.solve(
            actions,
            context=context,
            escalate_on_evidence_gap=escalate_on_evidence_gap,
        )
        evidence_requests = tuple(
            gap for action in actions for gap in action.evidence_gaps
        )
        warnings = tuple(warning for metric in metrics for warning in metric.warnings)
        human_review = bool(
            evidence_requests
            or any(
                excluded.decision in {Decision.DEFER, Decision.ESCALATE}
                for excluded in solution.excluded
            )
        )
        alternatives = tuple(
            action_id
            for action_id in solution.ranking
            if action_id != solution.selected
        )
        return DecisionBrief(
            decision=solution.decision,
            recommended_action=solution.selected,
            alternatives=alternatives,
            priority=solution.priority,
            excluded_actions=tuple(
                excluded.action_id for excluded in solution.excluded
            ),
            constraint_proofs=tuple(
                proof for excluded in solution.excluded for proof in excluded.proof
            ),
            ranking_proof=solution.ranking_proof,
            metric_summary={metric.metric: metric.score for metric in metrics},
            evidence_requests=evidence_requests,
            warnings=warnings,
            human_review_required=human_review,
            claim_boundary=(
                "NDSS provides decision support only. It does not replace legal, "
                "ethical, political, or institutional judgment."
            ),
            sources=(
                SourceRef(4, "7"),
                SourceRef(3, "10"),
            ),
        )
