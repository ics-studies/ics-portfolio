from __future__ import annotations

from ics_ds_eos import (
    ActionCategory,
    AffectedSubject,
    CIRBSpaceOrchestrator,
    CSIALevel,
    DeepSpaceAction,
    DeepSpaceActionProposal,
    DUType,
    GovernanceProcedure,
    Interval,
    ResourceAgent,
    ResourceScenario,
    RevAction,
    RevDecision,
    RevState,
    ScaleSpace,
    ScaleTime,
    SpaceResource,
    SpatialScope,
    Substrate,
    SubstrateType,
    TemporalScope,
    UncertaintyProfile,
    VerdictType,
    check_reversibility,
    evaluate_csia_deep,
    evaluate_ds_eos_status,
    evaluate_sre_fair,
)
from validation.ds_eos_acceptance import run_acceptance


def _csia_action(**overrides: object) -> DeepSpaceAction:
    values = {
        "action_id": "CSIA-1",
        "name": "Local test",
        "description": "A bounded local action.",
        "scale_time": ScaleTime.T1_RECENT,
        "scale_space": ScaleSpace.S1_LOCAL,
        "depth_scores": {
            "physical": 0.1,
            "ecological": 0.1,
            "cognitive": 0.0,
            "social": 0.1,
            "normative": 0.0,
            "cosmological": 0.0,
        },
        "outcome_values": (0.1, 0.2),
        "outcome_probabilities": (Interval(0.5, 0.7), Interval(0.3, 0.5)),
        "reversibility_physical": 1.0,
        "reversibility_institutional": 1.0,
        "reversibility_cognitive": 1.0,
        "uncertainty_profile": UncertaintyProfile(DUType.DU1_PARAMETRIC),
        "cascade_probabilities": {"only": 0.05},
    }
    values.update(overrides)
    return DeepSpaceAction(**values)


def test_csia_deep_detects_scale_and_redlines() -> None:
    low = evaluate_csia_deep(_csia_action())
    assert low.level in {CSIALevel.NEGLIGIBLE, CSIALevel.LOW}
    assert low.redline_violations == ()

    redline = evaluate_csia_deep(
        _csia_action(
            scale_space=ScaleSpace.S4_INTERSTELLAR,
            irreversible_interstellar=True,
            uncertainty_profile=UncertaintyProfile(DUType.DU4_PARADIGMATIC),
        )
    )
    assert redline.level == CSIALevel.MAXIMUM
    assert redline.redline_violations
    assert redline.risk_interval.high == 1.0


def test_rev_check_approves_reversible_and_vetoes_biodiversity_loss() -> None:
    before = RevState(
        entropy=10.0,
        biodiversity_index=1.0,
        knowledge_confidence={"shared": 1.0},
        cultural_diversity_index=1.0,
        agent_ucs={"person": 0.8},
    )
    action = RevAction(
        action_id="REV-1",
        name="Reversible test",
        time_horizon_years=1.0,
        undo_energy_joules=1e6,
    )
    approved = check_reversibility(action, before, before)
    assert approved.decision == RevDecision.APPROVE
    assert approved.aggregate > 0.8

    damaged = RevState(
        entropy=11.0,
        biodiversity_index=0.1,
        knowledge_confidence={"shared": 0.9},
        cultural_diversity_index=0.9,
        agent_ucs={"person": 0.8},
    )
    vetoed = check_reversibility(
        RevAction(
            action_id="REV-2",
            name="Damaging test",
            time_horizon_years=100.0,
            undo_energy_joules=1e15,
        ),
        before,
        damaged,
        has_exit_mechanism=False,
    )
    assert vetoed.decision == RevDecision.VETO
    assert any(hit.redline_id == "REV-R2" for hit in vetoed.redlines)


def _scenario(*, consume: float, future_represented: bool) -> ResourceScenario:
    agents = (
        ResourceAgent(
            "a",
            SubstrateType.BIOLOGICAL,
            ucs_estimate=0.8,
            is_represented=True,
        ),
        ResourceAgent(
            "b",
            SubstrateType.BIOLOGICAL,
            ucs_estimate=0.7,
            is_represented=True,
        ),
        ResourceAgent(
            "future",
            SubstrateType.BIOLOGICAL,
            ucs_estimate=0.8,
            is_represented=future_represented,
            is_future_generation=True,
            baseline_holdings=0.0,
        ),
    )
    resource = SpaceResource(
        "water",
        total_quantity=100.0,
        depletion_irreversible=True,
    )
    return ResourceScenario(
        scenario_id="SRE-1",
        agents=agents,
        resources=(resource,),
        allocation={"a": {"water": consume / 2}, "b": {"water": consume / 2}},
        governance=GovernanceProcedure(
            participating_agent_ids=frozenset({"a", "b", "future"}),
            representation_completeness=1.0,
            transparency_level=0.9,
            verifiability=0.9,
            dispute_mechanism=True,
            consultation_rounds=3,
            future_trustee_ids=frozenset({"future"}),
        ),
        time_horizon_years=100.0,
    )


def test_sre_fair_scores_equal_allocation_and_suppresses_redline() -> None:
    fair = evaluate_sre_fair(_scenario(consume=20.0, future_represented=True))
    assert fair.aggregate_score > 0.45
    assert fair.redline_violations == ()

    redline = evaluate_sre_fair(_scenario(consume=80.0, future_represented=False))
    assert redline.aggregate_score == 0.0
    assert redline.redline_violations


def test_cirb_space_redline_and_deep_uncertainty_paths() -> None:
    orchestrator = CIRBSpaceOrchestrator()
    meti = DeepSpaceActionProposal(
        title="Uncoordinated active beacon",
        applicant_id="applicant",
        description="METI broadcast without any recall channel.",
        action_category=ActionCategory.INTERSTELLAR_COMMUNICATION,
        spatial_scope=SpatialScope(
            1e16,
            1e15,
            crosses_planetary_boundary=True,
            crosses_stellar_boundary=True,
        ),
        temporal_scope=TemporalScope(1.0, 1000.0, True, False),
        affected_subjects=(AffectedSubject("humanity", Substrate.BIOLOGICAL),),
    )
    verdict = orchestrator.review(meti)
    assert verdict.verdict == VerdictType.REJECTED_REDLINE
    assert verdict.procedure.value == "full_committee"
    assert all(verdict.invariants.values())

    uncertain = DeepSpaceActionProposal(
        title="Uncertain local experiment",
        applicant_id="applicant",
        description="A bounded experiment with acknowledged deep uncertainty.",
        deep_uncertainty_declared=True,
        spatial_scope=SpatialScope(1000.0, 100.0, is_localized=True),
    )
    deferred = orchestrator.review(uncertain)
    assert deferred.verdict == VerdictType.DEFERRED
    assert all(deferred.invariants.values())


def test_ds_eos_five_module_status() -> None:
    status = evaluate_ds_eos_status()
    assert status.modules_complete is True
    assert status.integrated_review_complete is True
    assert set(status.module_ids) == {
        "PP-GRADER",
        "CSIA-DEEP",
        "REV-CHECK",
        "SRE-FAIR",
        "C-IRB-SPACE",
    }


def test_ds_eos_acceptance_gate_passes() -> None:
    report = run_acceptance()
    assert report["summary"] == {
        "checks": 6,
        "passed": 6,
        "failed": 0,
    }
