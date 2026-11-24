from __future__ import annotations

import json

from ics_ds_eos.cli import main


def _payload() -> dict[str, object]:
    return {
        "body": {
            "name": "Test Moon",
            "body_type": "icy_moon",
            "life_probability": 0.01,
            "life_probability_confidence": 0.8,
            "ecological_fragility": 0.7,
            "habitability": "low",
            "is_special_region": True,
        },
        "mission": {
            "mission_id": "CLI-1",
            "name": "CLI lander",
            "mission_type": "lander",
            "contact_depth": 3,
            "biosafety_level": 1,
            "operator": "test",
        },
    }


def test_cli_outputs_pp_assessment(tmp_path, capsys) -> None:
    path = tmp_path / "mission.json"
    path.write_text(json.dumps(_payload()), encoding="utf-8")
    assert main(["--input", str(path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["level"] >= 3
    assert output["cospar_category"]
    assert output["rule_findings"]


def test_cli_outputs_portable_core_record(tmp_path, capsys) -> None:
    path = tmp_path / "mission.json"
    path.write_text(json.dumps(_payload()), encoding="utf-8")
    assert main(["--input", str(path), "--format", "core"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["product_id"] == "ds-eos-pp-grader"
    assert output["controls"]
    assert output["claim_boundary"]
