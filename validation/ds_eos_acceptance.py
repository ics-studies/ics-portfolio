from __future__ import annotations

import argparse
import json
import platform
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

from ics_ds_eos import (
    ActionCategory,
    AffectedSubject,
    BodyType,
    CelestialBody,
    CIRBSpaceOrchestrator,
    ContactDepth,
    CSIALevel,
    DeepSpaceAction,
    DeepSpaceActionProposal,
    DUType,
    GovernanceProcedure,
    HabitabilityClass,
    Interval,
    Mission,
    MissionType,
    PPGrader,
    PPLevel,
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


def _csia_check() -> dict[str, Any]:
    result = evaluate_csia_deep(
        DeepSpaceAction(
            action_id="acceptance-csia",
            name="Irreversible interstellar action",
            description="Acceptance redline case.",
            scale_time=ScaleTime.T4_MILLENNIAL,
            scale_space=ScaleSpace.S4_INTERSTELLAR,
            depth_scores={
                "physical": 0.8,
                "ecological": 0.8,
                "cognitive": 0.5,
                "social": 0.7,
                "normative": 0.9,
                "cosmological": 0.8,
            },
            outcome_values=(0.8,),
            outcome_probabilities=(Interval(0.8, 1.0),),
            reversibility_physical=0.0,
            reversibility_institutional=0.1,
            reversibility_cognitive=0.2,
            uncertainty_profile=UncertaintyProfile(DUType.DU4_PARADIGMATIC),
            irreversible_interstellar=True,
        )
    )
    assert result.level == CSIALevel.MAXIMUM
    assert result.redline_violations
    return {"level": result.level.name, "risk": result.risk_interval.midpoint}


def _pp_check() -> dict[str, Any]:
    result = PPGrader().grade(
        CelestialBody(
            name="Mars",
            body_type=BodyType.ROCKY_PLANET,
            life_probability=0.2,
            life_probability_confidence=0.7,
            ecological_fragility=0.9,
            has_liquid_water=True,
            habitability=HabitabilityClass.MODERATE,
        ),
        Mission(
            mission_id="acceptance-pp",
            name="Restricted sample return",
            mission_type=MissionType.SAMPLE_RETURN,
            contact_depth=ContactDepth.SAMPLE_RETURN,
            sterilization_level=1.0,
            is_sterilized=True,
            returns_to_earth=True,
            biosafety_level=3,
        ),
    )
    assert result.level == PPLevel.PP_8
    return {"level": result.level.name}


def _rev_check() -> dict[str, Any]:
    before = RevState(
        entropy=0.0,
        biodiversity_index=1.0,
        knowledge_confidence={"shared": 1.0},
        cultural_diversity_index=1.0,
        agent_ucs={"agent": 0.8},
    )
    after = RevState(
        entropy=1.0,
        biodiversity_index=0.1,
        knowledge_confidence={"shared": 0.4},
        cultural_diversity_index=0.3,
        agent_ucs={"agent": 0.3},
    )
    result = check_reversibility(
        RevAction(
            action_id="acceptance-rev",
            name="Damaging action",
            time_horizon_years=100.0,
            undo_energy_joules=1e15,
        ),
        before,
        after,
        has_exit_mechanism=False,
        paradigm_lock=0.9,
    )
    assert result.decision == RevDecision.VETO
    assert result.redlines
    return {"decision": result.decision.value, "aggregate": result.aggregate}


def _sre_check() -> dict[str, Any]:
    scenario = ResourceScenario(
        scenario_id="acceptance-sre",
        agents=(
            ResourceAgent(
                "current-a",
                SubstrateType.BIOLOGICAL,
                ucs_estimate=0.8,
                is_represented=True,
            ),
            ResourceAgent(
                "current-b",
                SubstrateType.BIOLOGICAL,
                ucs_estimate=0.8,
                is_represented=True,
            ),
            ResourceAgent(
                "future",
                SubstrateType.BIOLOGICAL,
                ucs_estimate=0.8,
                is_future_generation=True,
                is_represented=False,
            ),
        ),
        resources=(SpaceResource("water", 100.0, depletion_irreversible=True),),
        allocation={
            "current-a": {"water": 40.0},
            "current-b": {"water": 40.0},
        },
        governance=GovernanceProcedure(),
    )
    result = evaluate_sre_fair(scenario)
    assert result.aggregate_score == 0.0
    assert result.redline_violations
    return {
        "aggregate": result.aggregate_score,
        "redlines": len(result.redline_violations),
    }


def _cirb_check() -> dict[str, Any]:
    proposal = DeepSpaceActionProposal(
        title="Uncoordinated METI",
        applicant_id="acceptance",
        description="METI broadcast with no recall path.",
        action_category=ActionCategory.INTERSTELLAR_COMMUNICATION,
        spatial_scope=SpatialScope(
            max_radius_meters=1e16,
            typical_radius_meters=1e15,
            crosses_planetary_boundary=True,
            crosses_stellar_boundary=True,
        ),
        temporal_scope=TemporalScope(
            1.0,
            1000.0,
            affects_future_generations=True,
        ),
        affected_subjects=(AffectedSubject("humanity", Substrate.BIOLOGICAL),),
    )
    result = CIRBSpaceOrchestrator().review(proposal)
    assert result.verdict == VerdictType.REJECTED_REDLINE
    assert all(result.invariants.values())
    return {
        "verdict": result.verdict.value,
        "procedure": result.procedure.value,
        "invariants": result.invariants,
    }


def _status_check() -> dict[str, Any]:
    status = evaluate_ds_eos_status()
    assert status.modules_complete
    assert status.integrated_review_complete
    return status.to_dict()


CHECKS: tuple[tuple[str, Callable[[], dict[str, Any]]], ...] = (
    ("csia_deep", _csia_check),
    ("pp_grader", _pp_check),
    ("rev_check", _rev_check),
    ("sre_fair", _sre_check),
    ("cirb_space", _cirb_check),
    ("five_module_status", _status_check),
)


def run_acceptance() -> dict[str, Any]:
    results = []
    for name, operation in CHECKS:
        try:
            results.append(
                {
                    "check": name,
                    "status": "passed",
                    "details": operation(),
                    "error": None,
                }
            )
        except Exception as exc:  # noqa: BLE001
            results.append(
                {
                    "check": name,
                    "status": "failed",
                    "details": {},
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
    return {
        "acceptance": "ics_ds_eos_five_module_reference",
        "date": date.today().isoformat(),
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
        },
        "summary": {
            "checks": len(results),
            "passed": sum(item["status"] == "passed" for item in results),
            "failed": sum(item["status"] == "failed" for item in results),
        },
        "results": results,
        "claim_boundary": (
            "Local reference integration only. It is not COSPAR compliance, "
            "mission assurance, launch authorization, legal advice, resource "
            "ownership, or proof of operational effectiveness."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    report = run_acceptance()
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if report["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
