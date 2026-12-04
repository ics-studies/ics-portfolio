from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from ics_cre_os.serialization import to_jsonable

from . import __version__
from .models import SynBioReviewRecord

_CLAIM_BOUNDARY = (
    "Decision support only: this record does not determine biological safety, "
    "legality or ethical justification, perform sequence screening, or replace "
    "an IBC, IRB, regulator or public-health authority."
)


@dataclass(frozen=True)
class GateFinding:
    code: str
    message: str
    severity: str = "blocking"

    def to_dict(self) -> dict[str, str]:
        return to_jsonable(self)


@dataclass(frozen=True)
class SynBioReview:
    record_id: str
    status: str
    gate_findings: tuple[GateFinding, ...]
    human_review_required: bool
    external_review_completed: bool
    safety_finding: None
    evidence_ids: tuple[str, ...]
    record_digest: str
    claim_boundary: str = _CLAIM_BOUNDARY
    product_id: str = "synbio-guardian"
    product_version: str = __version__

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


def _digest(record: SynBioReviewRecord) -> str:
    canonical = json.dumps(
        record.canonical_payload(),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _missing_references(
    record: SynBioReviewRecord, evidence_ids: tuple[str, ...]
) -> tuple[str, ...]:
    known = {item.evidence_id for item in record.evidence}
    return tuple(sorted(set(evidence_ids) - known))


def review_synbio_record(record: SynBioReviewRecord) -> SynBioReview:
    findings: list[GateFinding] = []

    if not record.policy_refs:
        findings.append(
            GateFinding(
                "policy_refs_missing",
                "At least one applicable policy reference is required.",
            )
        )
    if not record.evidence:
        findings.append(
            GateFinding("evidence_missing", "At least one evidence record is required.")
        )
    if record.screening.claimed:
        if not record.screening.provider_id:
            findings.append(
                GateFinding(
                    "screening_provider_missing",
                    "A screening attestation requires an identified provider.",
                )
            )
        if not record.screening.evidence_ids:
            findings.append(
                GateFinding(
                    "screening_evidence_missing",
                    "A claimed screening step requires linked evidence.",
                )
            )
    if not record.containment_evidence_ids:
        findings.append(
            GateFinding(
                "containment_evidence_missing",
                "At least one containment evidence reference is required.",
            )
        )
    if not record.mitigation_evidence_ids:
        findings.append(
            GateFinding(
                "mitigation_evidence_missing",
                "At least one mitigation evidence reference is required.",
            )
        )
    if not record.reviewers:
        findings.append(
            GateFinding(
                "reviewers_missing",
                "At least one authorized human reviewer is required.",
            )
        )
    if not record.approval_authority:
        findings.append(
            GateFinding(
                "approval_authority_missing",
                "An approval authority is required.",
            )
        )
    if not record.pause_authority:
        findings.append(
            GateFinding(
                "pause_authority_missing",
                "A named pause authority is required.",
            )
        )
    if not record.revocation_authority:
        findings.append(
            GateFinding(
                "revocation_authority_missing",
                "A named revocation authority is required.",
            )
        )
    if record.external_review_completed and not (
        record.external_review_evidence_ids
    ):
        findings.append(
            GateFinding(
                "external_review_evidence_missing",
                "Completed external review requires linked evidence.",
            )
        )

    referenced = (
        record.screening.evidence_ids
        + record.containment_evidence_ids
        + record.mitigation_evidence_ids
        + record.external_review_evidence_ids
    )
    missing_refs = _missing_references(record, referenced)
    if missing_refs:
        findings.append(
            GateFinding(
                "evidence_reference_missing",
                "Unresolved evidence references: " + ", ".join(missing_refs),
            )
        )

    ordered_findings = tuple(sorted(findings, key=lambda item: item.code))
    if ordered_findings:
        status = "blocked"
    elif not record.external_review_completed and (
        record.external_review_triggers
        or record.dual_use_review_required
        or record.cross_generational_review_required
    ):
        status = "external_review_required"
    else:
        status = "human_review_ready"

    return SynBioReview(
        record_id=record.project_id,
        status=status,
        gate_findings=ordered_findings,
        human_review_required=True,
        external_review_completed=record.external_review_completed,
        safety_finding=None,
        evidence_ids=tuple(item.evidence_id for item in record.evidence),
        record_digest=_digest(record),
    )
