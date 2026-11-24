from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

from ics_cre_os.crcsp import CandidateAction, CRCSPSolver, RedlineFinding


def build_actions(count: int) -> list[CandidateAction]:
    actions: list[CandidateAction] = []
    for index in range(count):
        action_id = f"action-{index:05d}"
        redlines = (
            (RedlineFinding("FRL-5", (f"evidence:{action_id}",), "test redline"),)
            if index % 10 == 0
            else ()
        )
        evidence_gaps = (f"evidence-gap:{action_id}",) if index % 10 == 1 else ()
        actions.append(
            CandidateAction(
                action_id=action_id,
                principle_scores={
                    "RFP": (index % 101) / 100,
                    "NRP": (index % 97) / 96,
                    "REV": (index % 89) / 88,
                },
                redline_findings=redlines,
                evidence_gaps=evidence_gaps,
            )
        )
    return actions


def measure(count: int) -> dict[str, Any]:
    actions = build_actions(count)
    started = time.perf_counter()
    solution = CRCSPSolver().solve(actions)
    elapsed = time.perf_counter() - started
    proof_entries = sum(len(item.proof) for item in solution.excluded) + len(
        solution.ranking_proof
    )
    return {
        "candidate_actions": count,
        "elapsed_seconds": round(elapsed, 6),
        "candidates_per_second": round(count / elapsed, 3),
        "selected": solution.selected,
        "excluded": len(solution.excluded),
        "ranked": len(solution.ranking),
        "proof_entries": proof_entries,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[100, 1_000, 5_000])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if any(size < 1 for size in args.sizes):
        raise SystemExit("all sizes must be positive")

    report = {
        "benchmark": "ics_cre_os_crcsp_finite_action_scale",
        "date": "2026-11-25",
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "scope": "single-process local reference implementation",
        "results": [measure(size) for size in args.sizes],
        "claim_boundary": (
            "Engineering throughput baseline only; not scientific validation, "
            "stress certification, or an external customer benchmark."
        ),
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
