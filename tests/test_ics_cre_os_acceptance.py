from __future__ import annotations

import json
from pathlib import Path

from validation.cre_os_acceptance import run_acceptance


def test_recorded_acceptance_matches_current_integration_run() -> None:
    recorded = json.loads(
        Path("validation/cre_os_acceptance_2026-11-25.json").read_text(encoding="utf-8")
    )
    current = run_acceptance()
    assert recorded["summary"] == current["summary"]
    assert recorded["summary"] == {"checks": 10, "passed": 10, "failed": 0}
    assert [item["check"] for item in recorded["results"]] == [
        item["check"] for item in current["results"]
    ]
