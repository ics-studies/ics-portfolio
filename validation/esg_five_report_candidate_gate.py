from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RECORD = ROOT / "validation/esg_five_report_candidates_2026-11-28.json"
VERDICTS = {"valid", "false_positive", "duplicate"}


def _sample_metrics(sample: dict[str, Any]) -> dict[str, Any]:
    decisions = sample["decisions"]
    counts = {
        verdict: sum(decision["verdict"] == verdict for decision in decisions)
        for verdict in VERDICTS
    }
    candidates = len(decisions)
    precision = counts["valid"] / candidates if candidates else 0.0
    duplicate_rate = counts["duplicate"] / candidates if candidates else 0.0
    return {
        "candidates": candidates,
        **counts,
        "unique_candidate_precision": round(precision, 4),
        "duplicate_rate": round(duplicate_rate, 4),
        "all_candidates_adjudicated": all(
            decision.get("verdict") in VERDICTS for decision in decisions
        ),
        "all_valid_candidates_have_source_evidence": all(
            decision.get("page") is not None
            or bool(decision.get("evidence_ref"))
            for decision in decisions
            if decision["verdict"] == "valid"
        ),
        "all_valid_candidates_have_page_evidence": all(
            decision.get("page") is not None
            for decision in decisions
            if decision["verdict"] == "valid"
        ),
        "structure_bands": sorted(
            {decision.get("structure_band") for decision in decisions}
        ),
    }


def evaluate_record(record: dict[str, Any]) -> dict[str, Any]:
    thresholds = record["thresholds"]
    samples: list[dict[str, Any]] = []
    all_decisions: list[dict[str, Any]] = []
    for sample in record["samples"]:
        metrics = _sample_metrics(sample)
        all_decisions.extend(sample["decisions"])
        checks = {
            "unique_candidate_precision": (
                metrics["unique_candidate_precision"]
                >= thresholds["minimum_unique_candidate_precision"]
            ),
            "duplicate_rate": (
                metrics["duplicate_rate"] <= thresholds["maximum_duplicate_rate"]
            ),
            "all_candidates_adjudicated": metrics["all_candidates_adjudicated"],
            "all_valid_candidates_have_source_evidence": metrics[
                "all_valid_candidates_have_source_evidence"
            ],
        }
        samples.append(
            {
                "id": sample["id"],
                "metrics": metrics,
                "checks": checks,
                "pass": all(checks.values()),
            }
        )

    bands = sorted(
        {
            decision.get("structure_band")
            for decision in all_decisions
            if decision.get("structure_band")
        }
    )
    overall_checks = {
        "all_samples_pass": all(sample["pass"] for sample in samples),
        "at_least_two_structure_bands": len(bands)
        >= thresholds["minimum_structure_bands"],
    }
    return {
        "gate": record["gate"],
        "thresholds": thresholds,
        "sample_count": len(samples),
        "candidate_count": len(all_decisions),
        "structure_bands": bands,
        "samples": samples,
        "overall_checks": overall_checks,
        "pass": all(overall_checks.values()),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_RECORD)
    args = parser.parse_args()
    record = json.loads(args.input.read_text(encoding="utf-8"))
    report = evaluate_record(record)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
