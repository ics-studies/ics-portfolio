from __future__ import annotations

import argparse
import json
import platform
import random
import sys
import time
from collections.abc import Callable
from typing import Any

from ics_cre_os.metrics import (
    CDI_DIMENSIONS,
    CSIA_DIMENSIONS,
    RFD_DIMENSIONS,
    RFD_OPERATORS,
    UCS_DIMENSIONS,
    MBCLAssessment,
    evaluate_cdi,
    evaluate_crv,
    evaluate_csia,
    evaluate_mbcl,
    evaluate_rfd_capacity,
    evaluate_ucs_structured,
)


def _measure(operation: Callable[[], Any], iterations: int) -> dict[str, float]:
    started = time.perf_counter()
    for _ in range(iterations):
        operation()
    elapsed = time.perf_counter() - started
    return {
        "iterations": iterations,
        "elapsed_seconds": round(elapsed, 6),
        "operations_per_second": round(iterations / elapsed, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=10_000)
    parser.add_argument("--output")
    args = parser.parse_args()
    if args.iterations < 1:
        raise SystemExit("--iterations must be positive")

    rng = random.Random(20261124)
    dimensions = {key: 0.5 for key in CSIA_DIMENSIONS}
    metric_cases: dict[str, Callable[[], Any]] = {
        "UCS_structured": lambda: evaluate_ucs_structured(
            {key: 0.5 for key in UCS_DIMENSIONS}
        ),
        "RFD_capacity": lambda: evaluate_rfd_capacity(
            {key: 0.5 for key in RFD_DIMENSIONS},
            {key: 0.5 for key in RFD_OPERATORS},
        ),
        "CRV": lambda: evaluate_crv(
            {
                "signal_clarity": 0.5,
                "verification_cost": 0.5,
                "time_delay": 0.5,
            },
            {
                "capability_match": 0.5,
                "incentive_alignment": 0.5,
                "external_constraints": 0.5,
                "monitoring_intensity": 0.5,
            },
            {
                "physical_reversibility": 0.5,
                "institutional_reversibility": 0.5,
                "cognitive_reversibility": 0.5,
            },
        ),
        "CDI": lambda: evaluate_cdi({key: 0.5 for key in CDI_DIMENSIONS}),
        "CSIA": lambda: evaluate_csia(dimensions),
    }

    results: dict[str, Any] = {}
    for name, operation in metric_cases.items():
        results[name] = _measure(operation, args.iterations)

    results["MBCL"] = _measure(
        lambda: evaluate_mbcl(
            MBCLAssessment(
                replication=rng.random(),
                impact=rng.random(),
                controllability=rng.random(),
                reversible=bool(rng.getrandbits(1)),
                self_replicating=bool(rng.getrandbits(1)),
                existential_risk=bool(rng.getrandbits(1)),
            )
        ),
        args.iterations,
    )

    report = {
        "benchmark": "ics_cre_os_reference_metrics",
        "date": "2026-11-24",
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "scope": "single-process local reference implementation",
        "results": results,
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered + "\n")
    print(rendered)


if __name__ == "__main__":
    main()
