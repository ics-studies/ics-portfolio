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


def test_cli_runs_evidence_gated_measurement(tmp_path, capsys) -> None:
    dimensions = {
        "information_integration": 0.5,
        "time_depth": 0.5,
        "reflexivity": 0.5,
        "value_sensitivity": 0.5,
        "sociality": 0.5,
    }
    source = {"volume": 4, "chapter": "4", "section": "4.1"}
    path = tmp_path / "measurement.json"
    path.write_text(
        json.dumps(
            {
                "metric": "ucs",
                "reviewer_id": "reviewer",
                "reviewed_at": "2026-11-25T03:00:00+00:00",
                "confirmed": True,
                "items": {
                    key: {
                        "value": value,
                        "evidence_ids": ["review:1"],
                        "rubric_id": "UCS-2.0.0",
                        "rationale": "reviewed",
                    }
                    for key, value in dimensions.items()
                },
                "evidence": [
                    {
                        "claim": "reviewed evidence",
                        "grade": "documented",
                        "spans": [
                            {
                                "evidence_id": "review:1",
                                "source": {
                                    "volume": 0,
                                    "chapter": "review",
                                    "version": None,
                                    "work": "TEST",
                                },
                                "locator": "review record",
                            }
                        ],
                    }
                ],
                "uncertainty": {
                    key: {
                        "kind": "risk",
                        "point": value,
                        "interval": {
                            "lower": value - 0.05,
                            "upper": value + 0.05,
                        },
                        "rationale": "reviewer interval",
                        "sources": [source],
                    }
                    for key, value in dimensions.items()
                },
            }
        ),
        encoding="utf-8",
    )
    assert main(["measure", "--input", str(path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["metric_id"] == "UCS"
    assert output["status"] == "calculated"
    assert output["primary"]["score"] is None
    assert output["audit"]["evidence_ids"] == ["review:1"]


def test_cli_builds_decision_brief_with_proof_trace(tmp_path, capsys) -> None:
    path = tmp_path / "decision.json"
    path.write_text(
        json.dumps(
            {
                "context": "deep_uncertainty",
                "actions": [
                    {
                        "action_id": "permitted",
                        "principle_scores": {
                            "RFP": 0.8,
                            "NRP": 0.7,
                            "REV": 0.9,
                        },
                        "attributes": {"review_complete": True},
                    },
                    {
                        "action_id": "forbidden",
                        "principle_scores": {
                            "RFP": 1.0,
                            "NRP": 1.0,
                            "REV": 1.0,
                        },
                        "redline_findings": [
                            {
                                "redline_id": "FRL-5",
                                "evidence_ids": ["audit:design"],
                                "rationale": "No verified shutdown or rollback path.",
                                "condition_evidence": {
                                    "关闭能力": ["audit:no-shutdown"],
                                    "回滚能力": ["audit:no-rollback"],
                                },
                            }
                        ],
                    },
                ],
                "metrics": [
                    {
                        "metric": "CRV",
                        "metric_version": "2.0.0",
                        "dimensions": {"observability": 0.7},
                        "score": 0.7,
                        "sources": [
                            {
                                "volume": 2,
                                "chapter": "24",
                                "section": "24.5",
                            }
                        ],
                    }
                ],
                "constraints": [
                    {
                        "constraint_id": "REVIEW",
                        "field": "attributes.review_complete",
                        "operator": "equals",
                        "expected": True,
                        "effect": "defer",
                        "rationale": "Review is required.",
                        "sources": [{"volume": 1, "chapter": "10"}],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    assert main(["decide", "--input", str(path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["recommended_action"] == "permitted"
    assert output["constraint_proofs"][0]["evidence_ids"] == [
        "audit:design",
        "audit:no-shutdown",
        "audit:no-rollback",
    ]
    assert {proof["constraint_id"] for proof in output["constraint_proofs"]} == {
        "FRL-5",
        "REVIEW",
    }
    assert output["constraint_evaluations"][0]["outcome"] == "satisfied"
    assert output["ranking_proof"][0]["action_id"] == "permitted"
    assert output["metric_details"][0]["metric"] == "CRV"


def test_cli_calibration_fails_closed_on_synthetic_data(tmp_path, capsys) -> None:
    path = tmp_path / "calibration.json"
    path.write_text(
        json.dumps(
            {
                "cases": [
                    {
                        "case_id": "synthetic-1",
                        "metric": "CSIA",
                        "metric_version": "2.0.0",
                        "input_sha256": "hash:1",
                        "expected": {"severity": 0.5},
                        "observed": {"severity": 0.5},
                        "origin": "synthetic",
                        "reviewer_id": "test-reviewer",
                        "reviewed_at": "2026-11-25T01:30:00+00:00",
                        "adjudication_ref": "review:1",
                        "human_overturned": True,
                    }
                ],
                "policy": {
                    "minimum_cases": 1,
                    "minimum_overturn_records": 1,
                },
            }
        ),
        encoding="utf-8",
    )
    assert main(["calibration", "--input", str(path)]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["passed"] is False
    assert output["gate_checks"]["synthetic_data_excluded"] is False
