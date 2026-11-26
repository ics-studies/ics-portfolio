from __future__ import annotations

import json
from pathlib import Path

import pytest

from ics_cre_os.crcsp import (
    CandidateAction,
    ConstraintKind,
    ConstraintOperator,
    ConstraintOutcome,
    ConstraintRule,
    ContextKind,
    CRCSPSolver,
    Decision,
    RedlineFinding,
)
from ics_cre_os.models import SourceRef


def action(
    name: str,
    rfp: float,
    nrp: float,
    rev: float,
    *,
    redlines: tuple[str, ...] = (),
    evidence_gaps: tuple[str, ...] = (),
    attributes: dict | None = None,
) -> CandidateAction:
    return CandidateAction(
        action_id=name,
        principle_scores={"RFP": rfp, "NRP": nrp, "REV": rev},
        redline_findings=tuple(
            RedlineFinding(
                redline,
                ("evidence",),
                "test finding",
                (
                    {
                        "关闭能力": ("shutdown-proof",),
                        "回滚能力": ("rollback-proof",),
                    }
                    if redline == "FRL-5"
                    else {}
                ),
            )
            for redline in redlines
        ),
        evidence_gaps=evidence_gaps,
        attributes=attributes or {},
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


def test_existential_emergency_uses_rev_nrp_rfp() -> None:
    actions = [
        action("freedom", rfp=0.9, nrp=0.1, rev=0.1),
        action("reversible", rfp=0.4, nrp=0.4, rev=0.9),
    ]
    existential = CRCSPSolver().solve(actions, ContextKind.EXISTENTIAL)
    emergency = CRCSPSolver().solve(actions, ContextKind.EMERGENCY)
    assert existential.priority == ("REV", "NRP", "RFP")
    assert existential.selected == "reversible"
    assert emergency.priority == existential.priority
    assert emergency.selected == existential.selected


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
            "hard redline FRL-5: 禁止关闭回滚机制; test finding; "
            "evidence_ids=evidence,shutdown-proof,rollback-proof"
        ),
    )
    proof = result.excluded[0].proof[0]
    assert proof.kind == ConstraintKind.REDLINE
    assert proof.evidence_ids == (
        "evidence",
        "shutdown-proof",
        "rollback-proof",
    )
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


def test_frl5_requires_shutdown_and_rollback_evidence() -> None:
    with pytest.raises(ValueError, match="subcondition"):
        RedlineFinding("FRL-5", ("evidence",), "missing subconditions")
    with pytest.raises(ValueError, match="subcondition"):
        RedlineFinding(
            "FRL-5",
            ("evidence",),
            "missing rollback",
            {"关闭能力": ("shutdown-proof",)},
        )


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


def test_recorded_constraint_scale_baseline_evaluates_every_rule_pair() -> None:
    report = json.loads(
        Path("validation/cre_os_crcsp_constraint_scale_2026-11-25.json").read_text(
            encoding="utf-8"
        )
    )
    row = report["results"][0]
    assert row["candidate_actions"] == 5_000
    assert row["constraint_rules"] == 20
    assert row["constraint_evaluations"] == 100_000
    assert row["elapsed_seconds"] > 0


def test_declarative_constraint_can_defer_with_evidence_trace() -> None:
    rule = ConstraintRule(
        "ROLLBACK-DRILL",
        "attributes.rollback_drill_passed",
        ConstraintOperator.EQUALS,
        True,
        Decision.DEFER,
        "A current rollback drill is required.",
        (SourceRef(1, "10", "10.5"),),
        evidence_field="attributes.rollback_evidence_ids",
        required_evidence=("Dated rollback drill record",),
    )
    result = CRCSPSolver().solve(
        [
            action(
                "incomplete",
                rfp=0.9,
                nrp=0.9,
                rev=0.9,
                attributes={
                    "rollback_drill_passed": False,
                    "rollback_evidence_ids": ["audit:rollback-1"],
                },
            )
        ],
        constraints=[rule],
    )
    assert result.decision == Decision.DEFER
    assert result.excluded[0].decision == Decision.DEFER
    proof = result.excluded[0].proof[0]
    assert proof.kind == ConstraintKind.ATTRIBUTE
    assert proof.evidence_ids == ("audit:rollback-1",)
    assert proof.missing_evidence == ("Dated rollback drill record",)


def test_missing_constraint_field_is_unresolved_and_escalates() -> None:
    rule = ConstraintRule(
        "REQUIRED-CONTAINMENT",
        "attributes.containment_verified",
        ConstraintOperator.EQUALS,
        True,
        Decision.ESCALATE,
        "Containment evidence must be assessed.",
        (SourceRef(2, "21"),),
    )
    evaluation = rule.evaluate(action("missing", 0.5, 0.5, 0.5))
    assert evaluation.action_id == "missing"
    assert evaluation.outcome == ConstraintOutcome.UNRESOLVED
    result = CRCSPSolver().solve(
        [action("missing", 0.5, 0.5, 0.5)],
        constraints=[rule],
    )
    assert result.decision == Decision.ESCALATE


def test_constraint_deny_takes_precedence_and_keeps_all_proofs() -> None:
    rules = [
        ConstraintRule(
            "MIN-REV",
            "principle_scores.REV",
            ConstraintOperator.GREATER_OR_EQUAL,
            0.5,
            Decision.DEFER,
            "Revision capacity is below the review threshold.",
            (SourceRef(1, "9"),),
        ),
        ConstraintRule(
            "NO-HARD-DEPENDENCY",
            "attributes.hard_dependency",
            ConstraintOperator.NOT_EQUALS,
            True,
            Decision.DENY,
            "The action creates a prohibited hard dependency.",
            (SourceRef(1, "10"),),
        ),
    ]
    result = CRCSPSolver().solve(
        [
            action(
                "conflicted",
                rfp=0.9,
                nrp=0.9,
                rev=0.1,
                attributes={"hard_dependency": True},
            )
        ],
        constraints=rules,
    )
    assert result.decision == Decision.DENY
    assert result.excluded[0].decision == Decision.DENY
    assert len(result.excluded[0].proof) == 2
    assert {proof.constraint_id for proof in result.excluded[0].proof} == {
        "MIN-REV",
        "NO-HARD-DEPENDENCY",
    }
    assert {
        (item.action_id, item.constraint_id, item.outcome)
        for item in result.constraint_evaluations
    } == {
        ("conflicted", "MIN-REV", ConstraintOutcome.VIOLATED),
        ("conflicted", "NO-HARD-DEPENDENCY", ConstraintOutcome.VIOLATED),
    }


def test_constraint_set_operators_are_deterministic() -> None:
    rule = ConstraintRule(
        "REQUIRED-REVIEWS",
        "attributes.review_types",
        ConstraintOperator.CONTAINS_ALL,
        ["legal", "ethics"],
        Decision.DENY,
        "Both legal and ethics review records are required.",
        (SourceRef(1, "10"),),
    )
    failing = CRCSPSolver().solve(
        [
            action(
                "one-review",
                0.8,
                0.8,
                0.8,
                attributes={"review_types": ["legal"]},
            )
        ],
        constraints=[rule],
    )
    assert failing.decision == Decision.DENY
    passing_rule = ConstraintRule(
        "REQUIRED-REVIEWS",
        "attributes.review_types",
        ConstraintOperator.CONTAINS_ALL,
        ["legal", "ethics"],
        Decision.DENY,
        "Both legal and ethics review records are required.",
        (SourceRef(1, "10"),),
    )
    passing = CRCSPSolver().solve(
        [
            action(
                "two-reviews",
                0.1,
                0.1,
                0.1,
                attributes={"review_types": ["legal", "ethics", "security"]},
            )
        ],
        constraints=[passing_rule],
    )
    assert passing.decision == Decision.ALLOW
    assert passing.constraint_evaluations[0].outcome == ConstraintOutcome.SATISFIED
