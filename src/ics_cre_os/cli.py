from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from . import __version__
from .calibration import (
    CalibrationCase,
    CalibrationOrigin,
    CalibrationPolicy,
    evaluate_calibration,
)
from .crcsp import (
    CandidateAction,
    ConstraintOperator,
    ConstraintRule,
    ContextKind,
    Decision,
    RedlineFinding,
)
from .metrics import (
    MBCLAssessment,
    evaluate_cdi,
    evaluate_crv,
    evaluate_csia,
    evaluate_mbcl,
    evaluate_rfd_capacity,
    evaluate_ucs_research_score,
    evaluate_ucs_structured,
    rfd_delta,
)
from .models import MetricResult, SourceRef
from .ndss import NDSS
from .serialization import to_json
from .version import SemVer


def _load_json(path: str) -> dict[str, Any]:
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise TypeError("input JSON must be an object")
    return value


def _evaluate(metric: str, payload: dict[str, Any]) -> Any:
    if metric == "ucs":
        if payload.get("research", False):
            return evaluate_ucs_research_score(
                payload["dimensions"],
                payload.get("weights"),
            )
        return evaluate_ucs_structured(payload["dimensions"])
    if metric == "rfd":
        if "before" in payload or "after" in payload:
            return {"delta_rfd": rfd_delta(payload["before"], payload["after"])}
        return evaluate_rfd_capacity(payload["dimensions"], payload["operators"])
    if metric == "crv":
        return evaluate_crv(
            payload["observability"],
            payload["enforceability"],
            payload["reversibility"],
            payload.get("observability_weights"),
            payload.get("reversibility_weights"),
        )
    if metric == "cdi":
        return evaluate_cdi(payload["dimensions"], payload.get("weights"))
    if metric == "mbcl":
        return evaluate_mbcl(MBCLAssessment(**payload))
    if metric == "csia":
        return evaluate_csia(payload["dimensions"], payload.get("weights"))
    raise ValueError(f"unknown metric: {metric}")


def _decision_brief(payload: dict[str, Any]) -> Any:
    actions = []
    for raw in payload.get("actions", ()):
        actions.append(
            CandidateAction(
                action_id=str(raw["action_id"]),
                principle_scores={
                    str(key): float(value)
                    for key, value in dict(raw["principle_scores"]).items()
                },
                redline_findings=tuple(
                    RedlineFinding(
                        redline_id=str(item["redline_id"]),
                        evidence_ids=tuple(
                            str(value) for value in item.get("evidence_ids", ())
                        ),
                        rationale=str(item["rationale"]),
                    )
                    for item in raw.get("redline_findings", ())
                ),
                evidence_gaps=tuple(
                    str(value) for value in raw.get("evidence_gaps", ())
                ),
                attributes=dict(raw.get("attributes", {})),
            )
        )
    constraints = [
        ConstraintRule(
            constraint_id=str(raw["constraint_id"]),
            field=str(raw["field"]),
            operator=ConstraintOperator(str(raw["operator"])),
            expected=raw.get("expected"),
            effect=Decision(str(raw.get("effect", Decision.DEFER.value))),
            rationale=str(raw["rationale"]),
            sources=tuple(SourceRef(**source) for source in raw.get("sources", ())),
            evidence_field=(
                str(raw["evidence_field"]) if raw.get("evidence_field") else None
            ),
            required_evidence=tuple(
                str(value) for value in raw.get("required_evidence", ())
            ),
        )
        for raw in payload.get("constraints", ())
    ]
    metrics = []
    for raw in payload.get("metrics", ()):
        metrics.append(
            MetricResult(
                metric=str(raw["metric"]),
                metric_version=str(raw["metric_version"]),
                dimensions={
                    str(key): float(value)
                    for key, value in dict(raw["dimensions"]).items()
                },
                score=float(raw["score"]) if raw.get("score") is not None else None,
                sources=tuple(SourceRef(**source) for source in raw.get("sources", ())),
                warnings=tuple(str(value) for value in raw.get("warnings", ())),
                claim_boundary=str(raw.get("claim_boundary", "")),
                status=str(raw.get("status", "calculated")),
            )
        )
    return NDSS().assess(
        actions,
        metrics,
        context=ContextKind(str(payload.get("context", ContextKind.ROUTINE.value))),
        escalate_on_evidence_gap=bool(payload.get("escalate_on_evidence_gap", False)),
        constraints=constraints,
    )


def _calibration_report(payload: dict[str, Any]) -> Any:
    cases = []
    for raw in payload.get("cases", ()):
        cases.append(
            CalibrationCase(
                case_id=str(raw["case_id"]),
                metric=str(raw["metric"]),
                metric_version=str(raw["metric_version"]),
                input_sha256=str(raw["input_sha256"]),
                expected={
                    str(key): float(value)
                    for key, value in dict(raw["expected"]).items()
                },
                observed={
                    str(key): float(value)
                    for key, value in dict(raw["observed"]).items()
                },
                expected_status=str(raw.get("expected_status", "calculated")),
                observed_status=str(raw.get("observed_status", "calculated")),
                origin=CalibrationOrigin(
                    str(raw.get("origin", CalibrationOrigin.REAL_PUBLIC.value))
                ),
                reviewer_id=str(raw["reviewer_id"]),
                reviewed_at=datetime.fromisoformat(str(raw["reviewed_at"])),
                adjudication_ref=str(raw["adjudication_ref"]),
                source_refs=tuple(
                    SourceRef(**source) for source in raw.get("source_refs", ())
                ),
                human_overturned=bool(raw.get("human_overturned", False)),
            )
        )
    policy = CalibrationPolicy(**dict(payload.get("policy", {})))
    return evaluate_calibration(cases, policy)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ics-cre-os")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check-version")
    check.add_argument("version")

    metric = commands.add_parser("metric")
    metric.add_argument("name", choices=["ucs", "rfd", "crv", "cdi", "mbcl", "csia"])
    metric.add_argument("--input", required=True, help="JSON file or '-' for stdin")

    decision = commands.add_parser("decide")
    decision.add_argument("--input", required=True, help="JSON file or '-' for stdin")

    calibration = commands.add_parser("calibration")
    calibration.add_argument(
        "--input",
        required=True,
        help="JSON file or '-' for stdin",
    )

    args = parser.parse_args(argv)
    try:
        if args.command == "check-version":
            parsed = SemVer.parse(args.version)
            print(parsed)
            return 0
        if args.command == "calibration":
            report = _calibration_report(_load_json(args.input))
            print(to_json(report.to_dict(), pretty=True))
            return 0 if report.passed else 1
        if args.command == "decide":
            result = _decision_brief(_load_json(args.input))
        else:
            result = _evaluate(args.name, _load_json(args.input))
        print(to_json(result, pretty=True))
        return 0
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
        return 2
