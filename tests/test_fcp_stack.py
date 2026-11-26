from __future__ import annotations

import json

from ics_fcp_stack import (
    BiosignatureEvidence,
    BiosignatureProtocolStage,
    CoordinationContext,
    DisclosureStage,
    FCPEvent,
    FCPStack,
    SignalEvidence,
    SignalProtocolStage,
    TranslationOption,
    TranslationPacket,
    TranslationStatus,
)
from ics_fcp_stack.cli import main
from validation.fcp_stack_acceptance import run_acceptance


def test_weak_signal_stays_in_evidence_hold() -> None:
    review = FCPStack().review(
        FCPEvent(
            event_id="weak",
            title="Unconfirmed drift",
            signal=SignalEvidence(independent_detections=1),
        )
    )
    assert review.signal is not None
    assert review.signal.stage == SignalProtocolStage.INSUFFICIENT_EVIDENCE
    assert review.signal.disclosure_stage == DisclosureStage.HOLD
    assert review.human_review_questions


def test_strong_signal_and_translation_remain_protocol_only() -> None:
    review = FCPStack().review(
        FCPEvent(
            event_id="strong",
            title="Multi-station candidate",
            signal=SignalEvidence(
                independent_detections=3,
                reproducible=True,
                terrestrial_interference_excluded=True,
                instrumental_artifact_excluded=True,
                astrophysical_explanation_excluded=False,
                narrowband=True,
                directionality=0.9,
                information_content=0.8,
            ),
            translation=TranslationPacket(
                source_id="signal",
                options=(
                    TranslationOption(
                        "a",
                        "Intentional structure",
                        cultural_perspective="information theory",
                        confidence=0.6,
                    ),
                    TranslationOption(
                        "b",
                        "Unknown natural process",
                        cultural_perspective="astrophysics",
                        confidence=0.5,
                    ),
                ),
                ambiguity_notes=("Meaning remains underdetermined.",),
            ),
            coordination=CoordinationContext(
                jurisdictions=("jurisdiction-a", "jurisdiction-b"),
                organizations=("observatory", "international-body"),
                national_security_sensitive=True,
                dispute_resolution_route="joint scientific board",
                audit_log_public=True,
            ),
        )
    )
    assert review.signal is not None
    assert review.signal.stage == SignalProtocolStage.INTERPRETIVE_REVIEW
    assert review.translation is not None
    assert review.translation.status == TranslationStatus.MULTIPLE_OPTIONS
    assert any("reply" in claim for claim in review.prohibited_claims)


def test_biosignature_contamination_blocks_protocol_progression() -> None:
    review = FCPStack().review(
        FCPEvent(
            event_id="bio",
            title="Uncontrolled sample",
            biosignature=BiosignatureEvidence(
                sample_chain_of_custody=False,
                contamination_controls_valid=False,
            ),
        )
    )
    assert review.biosignature is not None
    assert (
        review.biosignature.stage
        == BiosignatureProtocolStage.REJECTED_FOR_CONTAMINATION
    )
    assert review.biosignature.containment_required is False
    assert review.disclosure_sequence


def test_protocol_review_exports_portable_core_record() -> None:
    review = FCPStack().review(
        FCPEvent(
            event_id="core",
            title="Protocol record",
            signal=SignalEvidence(independent_detections=1),
        )
    )
    record = review.to_core_record()
    assert record.product_id == "fcp-stack"
    assert record.controls
    assert record.claim_boundary
    restored = type(record).from_dict(record.to_dict())
    assert restored == record


def test_fcp_cli_status_and_review(tmp_path, capsys) -> None:
    assert main(["status"]) == 0
    status = json.loads(capsys.readouterr().out)
    assert len(status["modules"]) == 5

    path = tmp_path / "event.json"
    path.write_text(
        json.dumps(
            {
                "event_id": "cli",
                "title": "CLI event",
                "signal": {
                    "independent_detections": 1,
                },
            }
        ),
        encoding="utf-8",
    )
    assert main(["review", "--input", str(path)]) == 0
    review = json.loads(capsys.readouterr().out)
    assert review["event_id"] == "cli"
    assert review["signal"]["stage"] == "insufficient_evidence"


def test_fcp_acceptance_gate_passes() -> None:
    report = run_acceptance()
    assert report["summary"] == {
        "checks": 7,
        "passed": 7,
        "failed": 0,
    }
