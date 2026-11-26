from __future__ import annotations

import argparse
import json
import platform
import sys
from datetime import date
from pathlib import Path
from typing import Any

from ics_fcp_stack import (
    BiosignatureEvidence,
    BiosignatureProtocolStage,
    CoordinationContext,
    FCPEvent,
    FCPStack,
    SignalEvidence,
    SignalProtocolStage,
    TranslationOption,
    TranslationPacket,
    TranslationStatus,
)


def run_acceptance() -> dict[str, Any]:
    stack = FCPStack()
    weak = stack.review(
        FCPEvent(
            event_id="weak",
            title="Weak candidate",
            signal=SignalEvidence(independent_detections=1),
        )
    )
    signal_check = bool(
        weak.signal and weak.signal.stage == SignalProtocolStage.INSUFFICIENT_EVIDENCE
    )

    biosignature = stack.review(
        FCPEvent(
            event_id="bio",
            title="Contamination case",
            biosignature=BiosignatureEvidence(
                sample_chain_of_custody=False,
                contamination_controls_valid=False,
            ),
        )
    )
    biosignature_check = bool(
        biosignature.biosignature
        and biosignature.biosignature.stage
        == BiosignatureProtocolStage.REJECTED_FOR_CONTAMINATION
    )

    combined = stack.review(
        FCPEvent(
            event_id="combined",
            title="Combined protocol case",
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
                source_id="candidate",
                options=(
                    TranslationOption(
                        "a",
                        "Intentional structure",
                        cultural_perspective="information theory",
                        confidence=0.6,
                    ),
                    TranslationOption(
                        "b",
                        "Natural analogue",
                        cultural_perspective="astrophysics",
                        confidence=0.5,
                    ),
                ),
                ambiguity_notes=("Meaning is unresolved.",),
            ),
            coordination=CoordinationContext(
                jurisdictions=("A", "B"),
                organizations=("observatory", "international-body"),
                national_security_sensitive=True,
                dispute_resolution_route="joint board",
                audit_log_public=True,
            ),
        )
    )
    translation_check = bool(
        combined.translation
        and combined.translation.status == TranslationStatus.MULTIPLE_OPTIONS
    )
    disclosure_check = len(combined.disclosure_sequence) >= 3
    coordination_check = any(
        "national-security" in requirement
        for requirement in combined.coordination_requirements
    )
    core = combined.to_core_record()
    core_check = bool(core.controls and core.claim_boundary)

    checks = {
        "signal_protocol": signal_check,
        "biosignature_protocol": biosignature_check,
        "translation_protocol": translation_check,
        "social_institutional_playbook": disclosure_check,
        "international_coordination": coordination_check,
        "portable_core_record": core_check,
        "no_reply_decision_overclaim": any(
            "reply" in claim for claim in combined.prohibited_claims
        ),
    }
    return {
        "acceptance": "ics_fcp_stack_five_module_reference",
        "date": date.today().isoformat(),
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
        },
        "checks": checks,
        "summary": {
            "checks": len(checks),
            "passed": sum(checks.values()),
            "failed": len(checks) - sum(checks.values()),
        },
        "claim_boundary": (
            "Open protocol reference only. It does not determine that contact "
            "occurred, interpret alien intent, decide whether humanity should "
            "reply, or replace any scientific, legal or governmental authority."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    report = run_acceptance()
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if report["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
