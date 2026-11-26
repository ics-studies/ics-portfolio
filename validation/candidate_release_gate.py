from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "release" / "candidate-release-state.json"
REQUIRED_GATES = tuple(f"P{index}" for index in range(11))
ALLOWED_STATUSES = {"PASS", "FAIL", "BLOCKED", "NOT_VERIFIED"}


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _string_list(value: Any) -> bool:
    return isinstance(value, list) and all(_nonempty_string(item) for item in value)


def _valid_review_date(value: Any) -> bool:
    if not _nonempty_string(value):
        return False
    try:
        reviewed_at = date.fromisoformat(value)
    except ValueError:
        return False
    return reviewed_at <= date.today()


def _evidence_exists(path_value: str, root: Path) -> bool:
    path = Path(path_value)
    if path.is_absolute():
        return False
    root_path = root.resolve()
    try:
        resolved = (root_path / path).resolve()
        resolved.relative_to(root_path)
    except (OSError, ValueError):
        return False
    return resolved.exists()


def evaluate_state(state: dict[str, Any], root: Path = ROOT) -> dict[str, Any]:
    raw_gates = state.get("gates")
    gates: dict[str, Any] = raw_gates if isinstance(raw_gates, dict) else {}
    present = set(gates)
    expected = set(REQUIRED_GATES)

    integrity_checks: dict[str, bool] = {
        "all_p0_p10_present": present == expected,
        "candidate_flag_boolean": isinstance(
            state.get("candidate_release_allowed"), bool
        ),
    }
    gate_details: dict[str, Any] = {}
    all_gates_pass = True
    all_gate_records_valid = True

    for gate_id in REQUIRED_GATES:
        gate = gates.get(gate_id)
        if not isinstance(gate, dict):
            integrity_checks[f"{gate_id}_record_valid"] = False
            all_gate_records_valid = False
            all_gates_pass = False
            gate_details[gate_id] = {
                "status": None,
                "pass": False,
                "record_valid": False,
                "errors": ["Gate record is missing or is not an object."],
            }
            continue

        status = gate.get("status")
        reviewer = gate.get("reviewer")
        reviewed_at = gate.get("reviewed_at")
        evidence = gate.get("evidence")
        blocking_issues = gate.get("blocking_issues")
        errors: list[str] = []

        status_valid = status in ALLOWED_STATUSES
        reviewer_valid = _nonempty_string(reviewer)
        review_date_valid = _valid_review_date(reviewed_at)
        evidence_valid = _string_list(evidence)
        blocking_issues_valid = _string_list(blocking_issues)

        if not status_valid:
            errors.append("Status is not one of PASS, FAIL, BLOCKED or NOT_VERIFIED.")
        if not reviewer_valid:
            errors.append("Reviewer is required.")
        if not review_date_valid:
            errors.append("Reviewed date must be a current or past ISO date.")
        if not evidence_valid:
            errors.append("Evidence must be a list of non-empty relative paths.")
        if not blocking_issues_valid:
            errors.append("Blocking issues must be a list of non-empty strings.")

        evidence_exists = evidence_valid and all(
            _evidence_exists(path_value, root) for path_value in evidence
        )
        if evidence_valid and not evidence_exists:
            errors.append(
                "At least one evidence artifact is missing or outside the root."
            )

        pass_gate = (
            status == "PASS"
            and reviewer_valid
            and review_date_valid
            and bool(evidence)
            and evidence_exists
            and blocking_issues == []
        )
        if status == "PASS" and not pass_gate:
            errors.append(
                "PASS requires reviewer, current reviewed date, existing evidence "
                "and no blocking issues."
            )
        if status != "PASS" and blocking_issues == []:
            errors.append("A non-PASS gate must state at least one blocking issue.")

        record_valid = status_valid and reviewer_valid and review_date_valid
        record_valid = (
            record_valid
            and evidence_valid
            and evidence_exists
            and blocking_issues_valid
            and (pass_gate or (status != "PASS" and bool(blocking_issues)))
        )
        integrity_checks[f"{gate_id}_record_valid"] = record_valid
        all_gate_records_valid = all_gate_records_valid and record_valid
        all_gates_pass = all_gates_pass and pass_gate
        gate_details[gate_id] = {
            "status": status,
            "reviewer": reviewer,
            "reviewed_at": reviewed_at,
            "evidence": evidence if isinstance(evidence, list) else [],
            "blocking_issues": (
                blocking_issues if isinstance(blocking_issues, list) else []
            ),
            "pass": pass_gate,
            "record_valid": record_valid,
            "errors": errors,
        }

    candidate_identity_complete = _nonempty_string(
        state.get("product")
    ) and _nonempty_string(state.get("candidate_version"))
    integrity_checks["all_gate_records_valid"] = all_gate_records_valid

    computed_release_allowed = (
        all_gate_records_valid and all_gates_pass and candidate_identity_complete
    )
    declared_value = state.get("candidate_release_allowed")
    declared_release_allowed = (
        declared_value if isinstance(declared_value, bool) else False
    )
    identity_required = all_gates_pass or declared_release_allowed
    integrity_checks["candidate_identity_sufficient"] = (
        candidate_identity_complete or not identity_required
    )
    integrity_checks["candidate_flag_matches_gates"] = (
        isinstance(declared_value, bool)
        and declared_release_allowed == computed_release_allowed
    )

    state_integrity_valid = all(integrity_checks.values())
    passed_checks = sum(integrity_checks.values())
    blocked_gates = [
        gate_id for gate_id, detail in gate_details.items() if not detail["pass"]
    ]

    return {
        "gate": "ics_candidate_release_p0_p10",
        "date": date.today().isoformat(),
        "policy_version": state.get("policy_version"),
        "product": state.get("product"),
        "candidate_version": state.get("candidate_version"),
        "candidate_identity_complete": candidate_identity_complete,
        "declared_candidate_release_allowed": declared_release_allowed,
        "candidate_release_allowed": computed_release_allowed,
        "state_integrity_valid": state_integrity_valid,
        "summary": {
            "required_gates": len(REQUIRED_GATES),
            "passed_gates": len(REQUIRED_GATES) - len(blocked_gates),
            "blocked_gates": len(blocked_gates),
            "integrity_checks": len(integrity_checks),
            "integrity_checks_passed": passed_checks,
            "integrity_checks_failed": len(integrity_checks) - passed_checks,
        },
        "blocked_gate_ids": blocked_gates,
        "gates": gate_details,
        "integrity_checks": integrity_checks,
    }


def run_gate(state_path: Path = STATE_PATH, root: Path = ROOT) -> dict[str, Any]:
    state = json.loads(state_path.read_text(encoding="utf-8"))
    return evaluate_state(state, root=root)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", default=str(STATE_PATH))
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--output")
    parser.add_argument(
        "--expect-blocked",
        action="store_true",
        help="Return success only when the declaration is valid and remains blocked.",
    )
    args = parser.parse_args()
    report = run_gate(Path(args.state), Path(args.root))
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    print(text, end="")
    if args.expect_blocked:
        success = (
            report["state_integrity_valid"]
            and report["candidate_release_allowed"] is False
            and report["declared_candidate_release_allowed"] is False
        )
    else:
        success = (
            report["state_integrity_valid"]
            and report["candidate_release_allowed"] is True
            and report["declared_candidate_release_allowed"] is True
        )
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
