from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from ics_cre_os.serialization import to_jsonable

from . import __version__
from .models import MemeticReviewRecord

_CLAIM_BOUNDARY = (
    "Decision support only: this record does not establish universal truth, "
    "prove intent or collusion, profile an individual, or authorize automated "
    "content removal or punishment."
)


@dataclass(frozen=True)
class Finding:
    code: str
    message: str
    severity: str = "blocking"

    def to_dict(self) -> dict[str, str]:
        return to_jsonable(self)


@dataclass(frozen=True)
class MemeticReview:
    record_id: str
    status: str
    provenance_state: str
    coordination_signal: str
    gate_findings: tuple[Finding, ...]
    boundary_notes: tuple[Finding, ...]
    truth_finding: None
    individual_score: None
    intent_finding: None
    evidence_ids: tuple[str, ...]
    record_digest: str
    claim_boundary: str = _CLAIM_BOUNDARY
    product_id: str = "memetic-firewall"
    product_version: str = __version__

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


def _digest(record: MemeticReviewRecord) -> str:
    canonical = json.dumps(
        record.canonical_payload(),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _missing_references(
    record: MemeticReviewRecord, evidence_ids: tuple[str, ...]
) -> tuple[str, ...]:
    known = {item.evidence_id for item in record.evidence}
    return tuple(sorted(set(evidence_ids) - known))


def review_memetic_record(record: MemeticReviewRecord) -> MemeticReview:
    findings: list[Finding] = []
    boundary_notes: list[Finding] = []

    if not record.claims:
        findings.append(Finding("claims_missing", "At least one claim is required."))
    if not record.evidence:
        findings.append(
            Finding("evidence_missing", "At least one evidence record is required.")
        )
    if not record.action_authority:
        findings.append(
            Finding(
                "action_authority_missing",
                "A named action authority is required.",
            )
        )
    if not record.legal_review_authority:
        findings.append(
            Finding(
                "legal_review_authority_missing",
                "A named legal-review authority is required.",
            )
        )
    if not record.correction_route:
        findings.append(
            Finding(
                "correction_route_missing",
                "A correction and appeal route is required.",
            )
        )
    if not record.permitted_actions:
        findings.append(
            Finding(
                "permitted_actions_missing",
                "At least one permitted action must be declared.",
            )
        )

    if any(
        not observation.authorized_access
        for observation in record.amplification_observations
    ):
        findings.append(
            Finding(
                "amplification_access_unauthorized",
                "Every amplification observation requires authorized access.",
            )
        )

    provenance_evidence_ids = tuple(
        evidence_id
        for assertion in record.provenance_assertions
        for evidence_id in assertion.evidence_ids
    )
    amplification_evidence_ids = tuple(
        evidence_id
        for observation in record.amplification_observations
        for evidence_id in observation.evidence_ids
    )
    provenance_missing_refs = _missing_references(record, provenance_evidence_ids)
    amplification_missing_refs = _missing_references(
        record, amplification_evidence_ids
    )
    missing_refs = tuple(
        sorted(set(provenance_missing_refs) | set(amplification_missing_refs))
    )
    if missing_refs:
        findings.append(
            Finding(
                "evidence_reference_missing",
                "Unresolved evidence references: " + ", ".join(missing_refs),
            )
        )

    provenance_without_evidence = any(
        not assertion.evidence_ids for assertion in record.provenance_assertions
    )
    if record.provenance_assertions and (
        provenance_without_evidence or provenance_missing_refs
    ):
        provenance_state = "provenance_unresolved"
        findings.append(
            Finding(
                "provenance_evidence_unresolved",
                "Provenance assertions must resolve to evidence records.",
            )
        )
    elif record.provenance_assertions:
        provenance_state = "provenance_evidence_present"
    else:
        provenance_state = "provenance_absent"
        boundary_notes.append(
            Finding(
                "provenance_not_truth_finding",
                "Absence of provenance evidence is not a finding of falsity.",
                severity="boundary",
            )
        )

    signals = {
        observation.coordination_signal.lower().strip()
        for observation in record.amplification_observations
        if observation.coordination_signal
        and observation.coordination_signal.lower().strip() != "none"
    }
    coordination_signal = (
        "possible_human_review"
        if signals
        else "none"
    )
    if coordination_signal != "none":
        boundary_notes.append(
            Finding(
                "coordination_signal_not_intent",
                "A coordination signal requires human review and does not prove intent.",
                severity="boundary",
            )
        )

    ordered_findings = tuple(sorted(findings, key=lambda item: item.code))
    ordered_notes = tuple(sorted(boundary_notes, key=lambda item: item.code))
    return MemeticReview(
        record_id=record.content_id,
        status="blocked" if ordered_findings else "human_review_ready",
        provenance_state=provenance_state,
        coordination_signal=coordination_signal,
        gate_findings=ordered_findings,
        boundary_notes=ordered_notes,
        truth_finding=None,
        individual_score=None,
        intent_finding=None,
        evidence_ids=tuple(item.evidence_id for item in record.evidence),
        record_digest=_digest(record),
    )
