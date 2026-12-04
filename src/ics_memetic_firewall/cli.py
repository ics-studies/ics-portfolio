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
from .engine import review_memetic_record
from .models import MemeticReviewRecord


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="memetic-firewall")
    commands = parser.add_subparsers(dest="command", required=True)
    review = commands.add_parser("review")
    review.add_argument("--input", required=True)
    commands.add_parser("status")
    add_mit_arbiter_commands(commands, "memetic-firewall")
    args = parser.parse_args(argv)
    if args.command == "mit-arbiter":
        return run_mit_arbiter_command(args, "memetic-firewall")
    try:
        if args.command == "status":
            print(
                to_json(
                    {
                        "product_id": "memetic-firewall",
                        "product_version": __version__,
                        "status": "local_candidate",
                        "modules": [
                            "Narrative Manipulation Monitor",
                            "Content Provenance Verifier",
                            "Algorithmic Amplification Auditor",
                            "Public Discourse Quality Assessor",
                            "Cross-Platform Coordination Protocol",
                        ],
                        "mit_arbiter_included": True,
                        "claim_boundary": (
                            "No universal truth finding, intent attribution, "
                            "individual profiling or automated enforcement."
                        ),
                    },
                    pretty=True,
                )
            )
            return 0
        record = MemeticReviewRecord.from_dict(_load(args.input))
        result = review_memetic_record(record)
        print(to_json(result, pretty=True))
        return 0
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        print(f"Memetic Firewall review failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
