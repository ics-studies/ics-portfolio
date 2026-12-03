from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from ics_cre_os.mit_arbiter_cli import (
    add_mit_arbiter_commands,
    run_mit_arbiter_command,
)
from ics_cre_os.serialization import to_json

from .cirb_space import (
    ActionCategory,
    AffectedSubject,
    CIRBSpaceOrchestrator,
    DeepSpaceActionProposal,
    SpatialScope,
    Substrate,
    TemporalScope,
)
from .csia_deep import (
    DeepSpaceAction,
    DUType,
    Interval,
    ScaleSpace,
    ScaleTime,
    UncertaintyProfile,
    evaluate_csia_deep,
)
from .pp_grader import (
    BodyType,
    CelestialBody,
    ContactDepth,
    HabitabilityClass,
    Mission,
    MissionType,
    PPGrader,
)
from .rev_check import RevAction, RevState, check_reversibility
from .sre_fair import (
    DiscountStructure,
    GovernanceProcedure,
    ResourceAgent,
    ResourceScenario,
    SpaceResource,
    SubstrateType,
    evaluate_sre_fair,
)
from .status import evaluate_ds_eos_status


def _load(path: str) -> dict[str, Any]:
    if path == "-":
        raw = sys.stdin.read()
    else:
        source = Path(path)
        if not source.is_file():
            raise ValueError(f"Input file not found: {source}")
        raw = source.read_text(encoding="utf-8")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise TypeError("input JSON must be an object")
    return value


def _render(value: Any) -> None:
    payload = value.to_dict() if hasattr(value, "to_dict") else value
    print(to_json(payload, pretty=True))


def _pp_grade(payload: dict[str, Any]) -> Any:
    body_data = dict(payload["body"])
    body_data["body_type"] = BodyType(str(body_data["body_type"]))
    body_data["habitability"] = HabitabilityClass(str(body_data["habitability"]))
    mission_data = dict(payload["mission"])
    mission_data["mission_type"] = MissionType(str(mission_data["mission_type"]))
    mission_data["contact_depth"] = ContactDepth(int(mission_data["contact_depth"]))
    return PPGrader().grade(CelestialBody(**body_data), Mission(**mission_data))


def _csia(payload: dict[str, Any]) -> Any:
    profile = payload.get("uncertainty_profile", {})
    action = DeepSpaceAction(
        action_id=str(payload["action_id"]),
        name=str(payload["name"]),
        description=str(payload.get("description", "")),
        scale_time=ScaleTime[int(payload.get("scale_time", "T1_RECENT"))],
        scale_space=ScaleSpace[int(payload.get("scale_space", "S1_LOCAL"))],
        depth_scores=dict(payload.get("depth_scores", {})),
        outcome_values=tuple(float(v) for v in payload.get("outcome_values", [0.0])),
        outcome_probabilities=tuple(
            item
            if isinstance(item, Interval)
            else Interval(float(item[0]), float(item[1]))
            for item in payload.get("outcome_probabilities", [[1.0, 1.0]])
        ),
        extinction_probability=float(payload.get("extinction_probability", 0.0)),
        reversibility_physical=float(payload.get("reversibility_physical", 1.0)),
        reversibility_institutional=float(
            payload.get("reversibility_institutional", 1.0)
        ),
        reversibility_cognitive=float(payload.get("reversibility_cognitive", 1.0)),
        uncertainty_profile=UncertaintyProfile(
            du_type=DUType[int(profile.get("du_type", 1))],
            model_count=int(profile.get("model_count", 1)),
        ),
        cascade_probabilities={
            str(key): float(value)
            for key, value in dict(payload.get("cascade_probabilities", {})).items()
        },
        irreversible_interstellar=bool(payload.get("irreversible_interstellar", False)),
        harms_other_civilization=bool(payload.get("harms_other_civilization", False)),
        active_seti_without_authorization=bool(
            payload.get("active_seti_without_authorization", False)
        ),
        cosmological_parameter_change=bool(
            payload.get("cosmological_parameter_change", False)
        ),
    )
    return evaluate_csia_deep(action)


def _rev(payload: dict[str, Any]) -> Any:
    before = RevState(**payload["before"])
    after = RevState(**payload["after"])
    action = RevAction(**payload["action"])
    return check_reversibility(
        action,
        before,
        after,
        paradigm_lock=float(payload.get("paradigm_lock", 0.0)),
        has_exit_mechanism=bool(payload.get("has_exit_mechanism", True)),
        institutional_undo_cost=float(payload.get("institutional_undo_cost", 0.2)),
    )


def _sre(payload: dict[str, Any]) -> Any:
    agents = tuple(
        ResourceAgent(
            **{
                **item,
                "substrate": SubstrateType(str(item["substrate"])),
            }
        )
        for item in payload["agents"]
    )
    resources = tuple(SpaceResource(**item) for item in payload["resources"])
    governance_data = dict(payload.get("governance", {}))
    governance_data["participating_agent_ids"] = frozenset(
        governance_data.get("participating_agent_ids", [])
    )
    governance_data["future_trustee_ids"] = frozenset(
        governance_data.get("future_trustee_ids", [])
    )
    discount = DiscountStructure(**payload.get("discount", {}))
    scenario = ResourceScenario(
        scenario_id=str(payload["scenario_id"]),
        agents=agents,
        resources=resources,
        allocation=dict(payload.get("allocation", {})),
        governance=GovernanceProcedure(**governance_data),
        discount=discount,
        time_horizon_years=float(payload.get("time_horizon_years", 100.0)),
    )
    return evaluate_sre_fair(scenario)


def _proposal(payload: dict[str, Any]) -> DeepSpaceActionProposal:
    spatial = payload.get("spatial_scope")
    temporal = payload.get("temporal_scope")
    subjects = tuple(
        AffectedSubject(
            **{
                **item,
                "substrate": Substrate(str(item.get("substrate", "unknown"))),
            }
        )
        for item in payload.get("affected_subjects", [])
    )
    return DeepSpaceActionProposal(
        title=str(payload["title"]),
        applicant_id=str(payload["applicant_id"]),
        description=str(payload["description"]),
        action_category=ActionCategory(str(payload.get("action_category", "other"))),
        spatial_scope=SpatialScope(**spatial) if spatial else None,
        temporal_scope=TemporalScope(**temporal) if temporal else None,
        affected_subjects=subjects,
        expected_benefits=tuple(payload.get("expected_benefits", [])),
        expected_harms=tuple(payload.get("expected_harms", [])),
        uncertainty_notes=tuple(payload.get("uncertainty_notes", [])),
        unknown_unknowns_acknowledgment=bool(
            payload.get("unknown_unknowns_acknowledgment", False)
        ),
        deep_uncertainty_declared=bool(payload.get("deep_uncertainty_declared", False)),
        reversibility_declaration=dict(payload.get("reversibility_declaration", {})),
        reversibility_plan=payload.get("reversibility_plan"),
        rollback_conditions=tuple(payload.get("rollback_conditions", [])),
        monitoring_plan=payload.get("monitoring_plan"),
        containment_plan=payload.get("containment_plan"),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ds-eos")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("pp-grade", "csia-deep", "rev-check", "sre-fair", "cirb-review"):
        command = commands.add_parser(name)
        command.add_argument("--input", required=True)
    commands.add_parser("status")
    add_mit_arbiter_commands(commands, "ds-eos")
    args = parser.parse_args(argv)
    if args.command == "mit-arbiter":
        return run_mit_arbiter_command(args, "ds-eos")
    try:
        if args.command == "status":
            _render(evaluate_ds_eos_status())
            return 0
        payload = _load(args.input)
        if args.command == "pp-grade":
            result = _pp_grade(payload)
        elif args.command == "csia-deep":
            result = _csia(payload)
        elif args.command == "rev-check":
            result = _rev(payload)
        elif args.command == "sre-fair":
            result = _sre(payload)
        else:
            result = CIRBSpaceOrchestrator().review(_proposal(payload))
        _render(result)
        return 0
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
