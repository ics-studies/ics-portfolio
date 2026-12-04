from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from typing import Any

from ics_cre_os.serialization import to_jsonable

from . import __version__
from .models import EvidenceGrade, IGTDecisionRecord

_CLAIM_BOUNDARY = (
    "Decision support only: this record does not provide investment, legal, "
    "fiduciary, actuarial or regulatory advice or certification."
)
_REQUIRED_CAPITAL_CLASSES = {
    "natural",
    "knowledge",
    "possibility",
    "negative_entropy",
}


@dataclass(frozen=True)
class GateFinding:
    code: str
    message: str
    severity: str = "blocking"

    def to_dict(self) -> dict[str, str]:
        return to_jsonable(self)


@dataclass(frozen=True)
class IGTReview:
    record_id: str
    as_of: date
    status: str
    gate_findings: tuple[GateFinding, ...]
    evidence_ids: tuple[str, ...]
    record_digest: str
    claim_boundary: str = _CLAIM_BOUNDARY
    truth_or_investment_finding: None = None
    product_id: str = "igt-sovereign"
    product_version: str = __version__

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


def _digest(record: IGTDecisionRecord) -> str:
    canonical = json.dumps(
        record.canonical_payload(),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def review_igt_decision(
    record: IGTDecisionRecord,
    *,
    as_of: date | None = None,
) -> IGTReview:
    review_date = as_of or date.today()
    findings: list[GateFinding] = []

    if not record.beneficiary_scope:
        findings.append(
            GateFinding(
                "future_beneficiaries_missing",
                "At least one future-beneficiary class is required.",
            )
        )
    if not record.evidence:
        findings.append(
            GateFinding("evidence_missing", "At least one evidence record is required.")
        )
    elif not any(
        item.grade
        in {
            EvidenceGrade.DOCUMENTED,
            EvidenceGrade.OPERATIONALLY_EVIDENCED,
            EvidenceGrade.INDEPENDENTLY_VERIFIED,
        }
        for item in record.evidence
    ):
        findings.append(
            GateFinding(
                "documented_evidence_missing",
                "At least one E2-E4 evidence record is required.",
            )
        )
    if any(
        item.grade is EvidenceGrade.CONTRADICTED for item in record.evidence
    ) and not record.disclosures:
        findings.append(
            GateFinding(
                "evidence_contradiction_unresolved",
                "Contradicted evidence requires an explicit disclosure.",
            )
        )

    missing_capital = sorted(_REQUIRED_CAPITAL_CLASSES - set(record.capital_effects))
    if missing_capital:
        findings.append(
            GateFinding(
                "capital_effects_incomplete",
                "Missing capital dimensions: " + ", ".join(missing_capital),
            )
        )

    reversibility = record.reversibility
    if not reversibility.reversible and not all(
        (
            reversibility.rollback_plan,
            reversibility.exit_plan,
            reversibility.compensation_route,
        )
    ):
        findings.append(
            GateFinding(
                "irreversibility_controls_missing",
                "An irreversible decision requires rollback, exit and "
                "compensation routes.",
            )
        )

    if record.authority.next_review_date < review_date:
        findings.append(
            GateFinding(
                "review_overdue",
                "The next review date has passed.",
            )
        )

    ordered_findings = tuple(sorted(findings, key=lambda item: item.code))
    return IGTReview(
        record_id=record.decision_id,
        as_of=review_date,
        status="blocked" if findings else "review_ready",
        gate_findings=ordered_findings,
        evidence_ids=tuple(item.evidence_id for item in record.evidence),
        record_digest=_digest(record),
    )
