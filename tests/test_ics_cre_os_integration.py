from __future__ import annotations

import random

from ics_cre_os.crcsp import CandidateAction, ContextKind, Decision
from ics_cre_os.metrics import (
    CDI_DIMENSIONS,
    CSIA_DIMENSIONS,
    RFD_DIMENSIONS,
    RFD_OPERATORS,
    UCS_DIMENSIONS,
    evaluate_cdi,
    evaluate_csia,
    evaluate_rfd_capacity,
    evaluate_ucs_structured,
)
from ics_cre_os.models import SourceRef
from ics_cre_os.ndss import NDSS
from ics_cre_os.sstp import Scenario, ScenarioType, StressTestEngine
from ics_cre_os.version import SemVer
from ics_cre_os.vgt import ChangeKind, VersionEntry, VersionRegistry


def test_shared_core_end_to_end() -> None:
    metrics = [
        evaluate_ucs_structured({key: 0.5 for key in UCS_DIMENSIONS}),
        evaluate_rfd_capacity(
            {key: 0.7 for key in RFD_DIMENSIONS},
            {key: 0.8 for key in RFD_OPERATORS},
        ),
        evaluate_cdi({key: 0.6 for key in CDI_DIMENSIONS}),
    ]
    csia = evaluate_csia({key: 0.4 for key in CSIA_DIMENSIONS})
    assert csia.level >= 1

    actions = [
        CandidateAction(
            "reversible",
            {"RFP": 0.7, "NRP": 0.7, "REV": 0.9},
        ),
        CandidateAction(
            "incomplete",
            {"RFP": 0.9, "NRP": 0.9, "REV": 0.8},
            evidence_gaps=("rollback exercise",),
        ),
    ]
    brief = NDSS().assess(actions, metrics, context=ContextKind.DEEP_UNCERTAINTY)
    assert brief.decision == Decision.ALLOW
    assert brief.recommended_action == "reversible"

    scenario = Scenario(
        "integration-aaf",
        ScenarioType.AAF,
        SemVer.parse("2.0.0"),
        20261124,
        {"severity": 0.8},
        SourceRef(5, "2"),
    )

    def integration_evaluator(
        current: Scenario, rng: random.Random
    ) -> dict[str, object]:
        sample = rng.random()
        passed = sample < current.parameters["severity"]
        return {
            "passed": passed,
            "findings": ("deterministic integration run",),
            "failure_modes": () if passed else ("severity threshold exceeded",),
            "metrics": {"severity": current.parameters["severity"]},
            "trace": {"evaluator": "integration-test"},
        }

    result = StressTestEngine().run(scenario, integration_evaluator)
    assert result.seed == 20261124
    assert isinstance(result.trace, dict)

    registry = VersionRegistry()
    registry.add(
        VersionEntry(
            version=SemVer.parse("2.0.0"),
            snapshot_hash="policy-root",
            change_kind=ChangeKind.MAJOR,
            rationale="ratify second edition",
            actor="author",
            approved_by="author",
            sources=(SourceRef(1, "10", "10.5"),),
        )
    )
    assert registry.latest.snapshot_hash == "policy-root"
