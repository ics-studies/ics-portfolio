from __future__ import annotations

from fastapi.testclient import TestClient

from ics_cre_os.api import app

client = TestClient(app)


def _request() -> dict:
    return {
        "actions": [
            {
                "action_id": "permitted",
                "principle_scores": {"RFP": 0.7, "NRP": 0.7, "REV": 0.9},
                "attributes": {"review_complete": True},
            },
            {
                "action_id": "forbidden",
                "principle_scores": {"RFP": 1.0, "NRP": 1.0, "REV": 1.0},
                "redline_findings": [
                    {
                        "redline_id": "FRL-5",
                        "evidence_ids": ["audit:design"],
                        "rationale": "Shutdown and rollback paths are absent.",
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
                "sources": [{"volume": 2, "chapter": "24", "section": "24.5"}],
            }
        ],
        "context": "deep_uncertainty",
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


def test_health_reports_local_api_version() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_decision_endpoint_returns_proofs() -> None:
    response = client.post("/v1/decisions", json=_request())
    assert response.status_code == 200
    payload = response.json()
    assert payload["recommended_action"] == "permitted"
    assert payload["constraint_proofs"][0]["evidence_ids"] == [
        "audit:design",
        "audit:no-shutdown",
        "audit:no-rollback",
    ]
    assert {proof["constraint_id"] for proof in payload["constraint_proofs"]} == {
        "FRL-5",
        "REVIEW",
    }
    assert payload["constraint_evaluations"][0]["action_id"] == "permitted"
    assert payload["constraint_evaluations"][0]["outcome"] == "satisfied"
    assert payload["ranking_proof"][0]["action_id"] == "permitted"


def test_decision_endpoint_rejects_unsourced_metric() -> None:
    payload = _request()
    payload["metrics"][0]["sources"] = []
    response = client.post("/v1/decisions", json=payload)
    assert response.status_code == 422
    assert "source" in response.json()["detail"]


def test_decision_endpoint_exposes_deep_metric_uncertainty() -> None:
    payload = _request()
    payload["metrics"] = [
        {
            "metric": "CSIA",
            "metric_version": "2.0.0",
            "dimensions": {"severity": 0.6},
            "score": 55.0,
            "interval": {"lower": 48.0, "upper": 76.0},
            "uncertainty_kind": "deep",
            "possible_levels": [2, 3, 4],
            "sources": [{"volume": 3, "chapter": "9"}],
        }
    ]
    response = client.post("/v1/decisions", json=payload)
    assert response.status_code == 200
    report = response.json()
    assert report["human_review_required"] is True
    assert report["metric_details"][0]["uncertainty_kind"] == "deep"
    assert report["metric_details"][0]["possible_levels"] == [2, 3, 4]
    assert any(
        "deep uncertainty" in item for item in report["uncertainty_requirements"]
    )


def test_decision_endpoint_rejects_missing_actions() -> None:
    response = client.post(
        "/v1/decisions",
        json={"actions": [], "metrics": _request()["metrics"]},
    )
    assert response.status_code == 422
