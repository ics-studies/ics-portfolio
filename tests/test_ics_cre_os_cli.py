from __future__ import annotations

import json

from ics_cre_os.cli import main


def test_cli_checks_version(capsys) -> None:
    assert main(["check-version", "2.0.0"]) == 0
    assert capsys.readouterr().out.strip() == "2.0.0"


def test_cli_evaluates_metric(tmp_path, capsys) -> None:
    path = tmp_path / "input.json"
    path.write_text(
        json.dumps(
            {
                "dimensions": {
                    "information_integration": 0.6,
                    "time_depth": 0.5,
                    "reflexivity": 0.4,
                    "value_sensitivity": 0.3,
                    "sociality": 0.2,
                },
                "research": True,
            }
        ),
        encoding="utf-8",
    )
    assert main(["metric", "ucs", "--input", str(path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["metric"] == "UCS"
    assert output["status"] == "experimental"
