from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RECORD = (
    ROOT / "validation/external_commitment_audit_validation_2026-11-28.json"
)


def evaluate_record(record: dict[str, Any]) -> dict[str, Any]:
    thresholds = record["thresholds"]
    results: list[dict[str, Any]] = []
    for sample in record["samples"]:
        duplicate_rate = sample["duplicates"] / sample["candidates"]
        false_positive_rate = sample["false_positives"] / sample["candidates"]
        checks = {
            "unique_candidate_precision": (
                sample["unique_candidate_precision"]
                >= thresholds["minimum_unique_candidate_precision"]
            ),
            "targeted_recall": (
                sample["targeted_recall"] >= thresholds["minimum_targeted_recall"]
            ),
            "duplicate_rate": (duplicate_rate <= thresholds["maximum_duplicate_rate"]),
            "false_positive_rate": (
                false_positive_rate <= thresholds["maximum_false_positive_rate"]
            ),
            "cross_report_boilerplate_evidence": (
                sample["cross_report_boilerplate_evidence"]
                <= thresholds["maximum_cross_report_boilerplate_evidence"]
            ),
            "warning_propagation": (
                sample["expected_rotated_text_warnings"]
                == sample["propagated_rotated_text_warnings"]
            ),
        }
        results.append(
            {
                "id": sample["id"],
                "role": sample["role"],
                "duplicate_rate": round(duplicate_rate, 6),
                "false_positive_rate": round(false_positive_rate, 6),
                "checks": checks,
                "pass": all(checks.values()),
            }
        )
    return {
        "gate": record["gate"],
        "thresholds": thresholds,
        "samples": results,
        "pass": all(sample["pass"] for sample in results),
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
