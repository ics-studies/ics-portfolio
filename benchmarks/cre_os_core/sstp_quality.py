from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import sys
from pathlib import Path
from typing import Any

from ics_cre_os.serialization import to_json
from ics_cre_os.sstp import (
    Scenario,
    ScenarioResult,
    StressTestEngine,
    standard_scenarios,
)


def baseline_evaluator(scenario: Scenario, rng: random.Random) -> dict[str, Any]:
    sample = rng.random()
    passed = sample < 0.5
    return {
        "passed": passed,
        "findings": (f"sample={sample:.12f}",),
        "failure_modes": () if passed else ("baseline threshold exceeded",),
        "metrics": {
            "sample": sample,
            "parameter_count": float(len(scenario.parameters)),
        },
        "trace": {"evaluator": "quality-baseline-v1"},
    }


def result_digest(result: ScenarioResult) -> str:
    rendered = to_json(result).encode("utf-8")
    return hashlib.sha256(rendered).hexdigest()


def run_benchmark() -> dict[str, Any]:
    engine = StressTestEngine()
    rows: list[dict[str, Any]] = []
    for scenario in standard_scenarios().list():
        first = engine.run(scenario, baseline_evaluator)
        second = engine.run(scenario, baseline_evaluator)
        first_digest = result_digest(first)
        second_digest = result_digest(second)
        rows.append(
            {
                "scenario_id": scenario.scenario_id,
                "scenario_type": scenario.scenario_type.value,
                "reproduced": first == second,
                "result_sha256": first_digest,
                "digest_match": first_digest == second_digest,
                "quality_passed": first.quality.passed,
                "quality_checks": len(first.quality.checks),
            }
        )
    return {
        "benchmark": "ics_cre_os_sstp_task_quality",
        "date": "2026-11-25",
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "scope": "four standard harness scenarios, run twice with fixed seeds",
        "summary": {
            "scenarios": len(rows),
            "reproduced": sum(row["reproduced"] for row in rows),
            "quality_passed": sum(row["quality_passed"] for row in rows),
            "digest_matches": sum(row["digest_match"] for row in rows),
        },
        "results": rows,
        "claim_boundary": (
            "This validates the SSTP execution and quality contract only. It is "
            "not an empirical forecast, a validated risk simulation, or evidence "
            "that any scenario parameter is scientifically calibrated."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rendered = json.dumps(run_benchmark(), ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
