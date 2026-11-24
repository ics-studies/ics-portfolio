from __future__ import annotations

import pytest

from ics_cre_os.crcsp import (
    CandidateAction,
    ContextKind,
    CRCSPSolver,
    Decision,
    RedlineFinding,
)


def action(
    name: str,
    rfp: float,
    nrp: float,
    rev: float,
    *,
    redlines: tuple[str, ...] = (),
    evidence_gaps: tuple[str, ...] = (),
) -> CandidateAction:
    return CandidateAction(
        action_id=name,
        principle_scores={"RFP": rfp, "NRP": nrp, "REV": rev},
        redline_findings=tuple(
            RedlineFinding(redline, ("evidence",), "test finding")
            for redline in redlines
        ),
        evidence_gaps=evidence_gaps,
    )


def test_routine_uses_rfp_nrp_rev() -> None:
    result = CRCSPSolver().solve(
        [
            action("freedom", rfp=0.9, nrp=0.1, rev=0.1),
            action("reversible", rfp=0.4, nrp=0.4, rev=0.9),
        ],
        ContextKind.ROUTINE,
    )
    assert result.priority == ("RFP", "NRP", "REV")
    assert result.selected == "freedom"


def test_deep_uncertainty_uses_rev_rfp_nrp() -> None:
    result = CRCSPSolver().solve(
        [
            action("freedom", rfp=0.9, nrp=0.1, rev=0.1),
            action("reversible", rfp=0.4, nrp=0.4, rev=0.9),
        ],
        ContextKind.DEEP_UNCERTAINTY,
    )
    assert result.priority == ("REV", "RFP", "NRP")
    assert result.selected == "reversible"


def test_redlines_exclude_before_scoring() -> None:
    result = CRCSPSolver().solve(
        [
            action("forbidden", rfp=1.0, nrp=1.0, rev=1.0, redlines=("FRL-5",)),
            action("permitted", rfp=0.1, nrp=0.1, rev=0.1),
        ]
    )
    assert result.selected == "permitted"
    assert result.excluded[0].decision == Decision.DENY
    assert result.excluded[0].reasons == (
        "hard redline FRL-5: 禁止部署不可关闭系统; test finding",
    )


def test_evidence_gap_defers_or_escalates() -> None:
    candidate = action("incomplete", 0.9, 0.9, 0.9, evidence_gaps=("rollback_test",))
    deferred = CRCSPSolver().solve([candidate])
    assert deferred.decision == Decision.DEFER
    assert deferred.excluded[0].decision == Decision.DEFER

    escalated = CRCSPSolver().solve([candidate], escalate_on_evidence_gap=True)
    assert escalated.decision == Decision.ESCALATE
    assert escalated.excluded[0].decision == Decision.ESCALATE


def test_no_candidate_after_constraints_is_denied() -> None:
    result = CRCSPSolver().solve(
        [action("forbidden", 1.0, 1.0, 1.0, redlines=("FRL-1",))]
    )
    assert result.decision == Decision.DENY
    assert result.selected is None
    assert result.ranking == ()


def test_duplicate_action_ids_are_rejected() -> None:
    with pytest.raises(ValueError, match="unique"):
        CRCSPSolver().solve(
            [
                action("same", 0.1, 0.1, 0.1),
                action("same", 0.2, 0.2, 0.2),
            ]
        )


def test_unknown_redline_ids_are_rejected() -> None:
    with pytest.raises(ValueError, match="unknown redline"):
        RedlineFinding("R-99", ("evidence",), "test finding")
