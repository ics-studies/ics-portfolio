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

from . import __version__
from .protocol import (
    BiosignatureEvidence,
    CoordinationContext,
    FCPEvent,
    FCPStack,
    SignalEvidence,
    TranslationOption,
    TranslationPacket,
)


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


def _event(payload: dict[str, Any]) -> FCPEvent:
    signal = SignalEvidence(**payload["signal"]) if payload.get("signal") else None
    biosignature = (
        BiosignatureEvidence(**payload["biosignature"])
        if payload.get("biosignature")
        else None
    )
    translation_data = payload.get("translation")
    translation = (
        TranslationPacket(
            source_id=str(translation_data["source_id"]),
            options=tuple(
                TranslationOption(**item)
                for item in translation_data.get("options", [])
            ),
            untranslatable_segments=tuple(
                translation_data.get("untranslatable_segments", [])
            ),
            ambiguity_notes=tuple(translation_data.get("ambiguity_notes", [])),
        )
        if translation_data
        else None
    )
    coordination = CoordinationContext(
        jurisdictions=tuple(payload.get("coordination", {}).get("jurisdictions", [])),
        organizations=tuple(payload.get("coordination", {}).get("organizations", [])),
        national_security_sensitive=bool(
            payload.get("coordination", {}).get(
                "national_security_sensitive",
                False,
            )
        ),
        religious_or_cultural_sensitivity=bool(
            payload.get("coordination", {}).get(
                "religious_or_cultural_sensitivity",
                False,
            )
        ),
        dispute_resolution_route=payload.get("coordination", {}).get(
            "dispute_resolution_route"
        ),
        audit_log_public=bool(
            payload.get("coordination", {}).get("audit_log_public", False)
        ),
    )
    return FCPEvent(
        event_id=str(payload["event_id"]),
        title=str(payload["title"]),
        signal=signal,
        biosignature=biosignature,
        translation=translation,
        coordination=coordination,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fcp-stack")
    commands = parser.add_subparsers(dest="command", required=True)
    review = commands.add_parser("review")
    review.add_argument("--input", required=True)
    review.add_argument("--format", choices=("review", "core"), default="review")
    commands.add_parser("status")
    add_mit_arbiter_commands(commands, "fcp-stack")
    args = parser.parse_args(argv)
    if args.command == "mit-arbiter":
        return run_mit_arbiter_command(args, "fcp-stack")
    try:
        if args.command == "status":
            print(
                to_json(
                    {
                        "version": __version__,
                        "status": "local_protocol_reference",
                        "modules": [
                            "signal-assessment",
                            "biosignature-assessment",
                            "cross-species-translation",
                            "social-institutional-playbook",
                            "international-coordination",
                        ],
                        "claim_boundary": (
                            "No First Contact determination, reply decision, "
                            "legal approval or institutional authority."
                        ),
                    },
                    pretty=True,
                )
            )
            return 0
        result = FCPStack().review(_event(_load(args.input)))
        output = result.to_core_record() if args.format == "core" else result
        print(
            to_json(
                output.to_dict() if hasattr(output, "to_dict") else output,
                pretty=True,
            )
        )
        return 0
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
