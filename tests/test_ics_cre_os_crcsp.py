from __future__ import annotations

import json
from pathlib import Path

import pytest

from ics_cre_os.crcsp import (
    CandidateAction,
    ConstraintKind,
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
    assert result.ranking_proof[0].action_id == "freedom"
    assert result.ranking_proof[0].ordered_scores == (
        ("RFP", 0.9),
        ("NRP", 0.1),
        ("REV", 0.1),
    )
    json.dumps(result.to_dict(), ensure_ascii=False)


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
        (
            "hard redline FRL-5: 禁止部署不可关闭系统; test finding; "
            "evidence_ids=evidence"
        ),
    )
    proof = result.excluded[0].proof[0]
    assert proof.kind == ConstraintKind.REDLINE
    assert proof.evidence_ids == ("evidence",)
    assert proof.sources[0].label() == "V1 Ch.10 §10.5.5 T5"


def test_evidence_gap_defers_or_escalates() -> None:
    candidate = action("incomplete", 0.9, 0.9, 0.9, evidence_gaps=("rollback_test",))
    deferred = CRCSPSolver().solve([candidate])
    assert deferred.decision == Decision.DEFER
    assert deferred.excluded[0].decision == Decision.DEFER
    assert deferred.excluded[0].proof[0].missing_evidence == ("rollback_test",)

    escalated = CRCSPSolver().solve([candidate], escalate_on_evidence_gap=True)
    assert escalated.decision == Decision.ESCALATE
    assert escalated.excluded[0].decision == Decision.ESCALATE
    assert escalated.excluded[0].proof[0].decision == Decision.ESCALATE


def test_no_candidate_after_constraints_is_denied() -> None:
    result = CRCSPSolver().solve(
        [action("forbidden", 1.0, 1.0, 1.0, redlines=("FRL-1",))]
    )
    assert result.decision == Decision.DENY
    assert result.selected is None
    assert result.ranking == ()
    assert result.ranking_proof == ()
    assert result.excluded[0].proof[0].evidence_ids == ("evidence",)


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


def test_scale_path_returns_one_ranking_proof_per_feasible_action() -> None:
    actions = [
        action(
            f"a-{index}",
            rfp=(index % 7) / 6,
            nrp=(index % 5) / 4,
            rev=(index % 3) / 2,
            redlines=("FRL-5",) if index % 11 == 0 else (),
            evidence_gaps=("rollback",) if index % 13 == 0 else (),
        )
        for index in range(500)
    ]
    result = CRCSPSolver().solve(actions)
    assert len(result.ranking) == len(result.ranking_proof)
    assert [proof.action_id for proof in result.ranking_proof] == list(result.ranking)
    assert all(item.proof for item in result.excluded)


def test_recorded_scale_baseline_has_complete_proof_counts() -> None:
    report = json.loads(
        Path("validation/cre_os_crcsp_scale_2026-11-25.json").read_text(
            encoding="utf-8"
        )
    )
    assert [row["candidate_actions"] for row in report["results"]] == [
        100,
        1_000,
        5_000,
    ]
    for row in report["results"]:
        assert row["ranked"] + row["excluded"] == row["candidate_actions"]
        assert row["proof_entries"] == row["candidate_actions"]
        assert row["elapsed_seconds"] > 0
