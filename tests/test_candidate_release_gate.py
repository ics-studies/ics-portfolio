from __future__ import annotations

import importlib.util
import json
from datetime import date
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _load_gate_module() -> ModuleType:
    path = ROOT / "validation" / "candidate_release_gate.py"
    spec = importlib.util.spec_from_file_location("candidate_release_gate", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GATE = _load_gate_module()


def _passing_state(root: Path) -> dict[str, Any]:
    gates: dict[str, Any] = {}
    for gate_id in GATE.REQUIRED_GATES:
        evidence = root / "evidence" / f"{gate_id}.txt"
        evidence.parent.mkdir(parents=True, exist_ok=True)
        evidence.write_text(f"{gate_id} evidence\n", encoding="utf-8")
        gates[gate_id] = {
            "status": "PASS",
            "reviewer": "Release reviewer",
            "reviewed_at": date.today().isoformat(),
            "evidence": [f"evidence/{gate_id}.txt"],
            "blocking_issues": [],
        }
    return {
        "policy_version": "1.0.0",
        "product": "example-product",
        "candidate_version": "1.0.0",
        "candidate_release_allowed": True,
        "gates": gates,
    }


def test_candidate_release_requires_all_p0_p10(tmp_path: Path) -> None:
    state = _passing_state(tmp_path)
    del state["gates"]["P10"]

    report = GATE.evaluate_state(state, root=tmp_path)

    assert report["candidate_release_allowed"] is False
    assert report["state_integrity_valid"] is False
    assert report["blocked_gate_ids"] == ["P10"]
    assert report["integrity_checks"]["all_p0_p10_present"] is False


def test_candidate_cannot_pass_with_missing_evidence(tmp_path: Path) -> None:
    state = _passing_state(tmp_path)
    (tmp_path / "evidence" / "P4.txt").unlink()

    report = GATE.evaluate_state(state, root=tmp_path)

    assert report["candidate_release_allowed"] is False
    assert report["state_integrity_valid"] is False
    assert report["gates"]["P4"]["pass"] is False
    assert report["integrity_checks"]["P4_record_valid"] is False


def test_candidate_cannot_pass_with_unresolved_blocker(tmp_path: Path) -> None:
    state = _passing_state(tmp_path)
    state["gates"]["P6"]["blocking_issues"] = ["Checkout not verified."]

    report = GATE.evaluate_state(state, root=tmp_path)

    assert report["candidate_release_allowed"] is False
    assert report["state_integrity_valid"] is False
    assert report["gates"]["P6"]["pass"] is False


def test_complete_evidence_backed_state_can_be_released(tmp_path: Path) -> None:
    state = _passing_state(tmp_path)

    report = GATE.evaluate_state(state, root=tmp_path)

    assert report["candidate_release_allowed"] is True
    assert report["state_integrity_valid"] is True
    assert report["summary"]["passed_gates"] == 11
    assert report["blocked_gate_ids"] == []


def test_current_portfolio_state_is_authorized_for_release() -> None:
    state = json.loads(
        (ROOT / "release" / "candidate-release-state.json").read_text(encoding="utf-8")
    )

    report = GATE.evaluate_state(state, root=ROOT)

    assert report["state_integrity_valid"] is True
    assert report["candidate_version"] == "1.0.1"
    assert report["candidate_release_allowed"] is True
    assert report["declared_candidate_release_allowed"] is True
    assert report["blocked_gate_ids"] == []
