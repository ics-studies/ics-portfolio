from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ics-cre-os")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check-version")
    check.add_argument("version")

    metric = commands.add_parser("metric")
    metric.add_argument("name", choices=["ucs", "rfd", "crv", "cdi", "mbcl", "csia"])
    metric.add_argument("--input", required=True, help="JSON file or '-' for stdin")

    args = parser.parse_args(argv)
    try:
        if args.command == "check-version":
            parsed = SemVer.parse(args.version)
            print(parsed)
            return 0
        result = _evaluate(args.name, _load_json(args.input))
        print(to_json(result, pretty=True))
        return 0
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
        return 2
