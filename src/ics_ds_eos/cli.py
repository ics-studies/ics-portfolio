from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from ics_cre_os.serialization import to_json

from . import __version__
from .pp_grader import (
    BodyType,
    CelestialBody,
    ContactDepth,
    HabitabilityClass,
    Mission,
    MissionType,
    PPGrader,
)


def _load_json(path: str) -> dict[str, Any]:
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    loaded = json.loads(raw)
    if not isinstance(loaded, dict):
        raise TypeError("input JSON must be an object")
    return loaded


def _build_inputs(payload: dict[str, Any]) -> tuple[CelestialBody, Mission]:
    raw_body = dict(payload["body"])
    raw_body["body_type"] = BodyType(str(raw_body["body_type"]))
    raw_body["habitability"] = HabitabilityClass(str(raw_body["habitability"]))
    raw_mission = dict(payload["mission"])
    raw_mission["mission_type"] = MissionType(str(raw_mission["mission_type"]))
    raw_mission["contact_depth"] = ContactDepth(int(raw_mission["contact_depth"]))
    return CelestialBody(**raw_body), Mission(**raw_mission)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ds-eos-pp-grader")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--input", required=True, help="JSON file or '-' for stdin")
    parser.add_argument(
        "--format",
        choices=("assessment", "core"),
        default="assessment",
        help="assessment result or PortableAuditRecord",
    )
    args = parser.parse_args(argv)
    try:
        body, mission = _build_inputs(_load_json(args.input))
        assessment = PPGrader(version=__version__).grade(body, mission)
        output = assessment.to_core_record() if args.format == "core" else assessment
        rendered = (
            to_json(output.to_dict(), pretty=True)
            if hasattr(output, "to_dict")
            else to_json(output, pretty=True)
        )
        print(rendered)
        return 0
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
        return 2
