from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Any

from ics_cre_os.serialization import to_jsonable
from ics_cre_os.version import SemVer

_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_SEQUENCE_PATTERN = re.compile(r"[ACGTU]{40,}", re.IGNORECASE)
_PEPTIDE_PATTERN = re.compile(r"[ACDEFGHIKLMNPQRSTVWY]{40,}", re.IGNORECASE)
_OPERATIONAL_PHRASES = (
    "increase transmissibility",
    "evade screening",
    "optimize pathogenicity",
    "enhance pathogenicity",
    "bypass screening",
    "design pathogen",
    "construct pathogen",
)

_ALLOWED_KEYS = {
    "project_id",
    "institution_id",
    "title",
    "jurisdiction",
    "work_category",
    "review_scope",
    "policy_refs",
    "screening",
    "containment_evidence_ids",
    "mitigation_evidence_ids",
    "reviewers",
    "approval_authority",
    "pause_authority",
    "revocation_authority",
    "dual_use_review_required",
    "cross_generational_review_required",
    "external_review_triggers",
    "external_review_completed",
    "external_review_evidence_ids",
    "unresolved_questions",
    "evidence",
    "record_version",
}

_PROHIBITED_KEYS = {
    "dna_sequence",
    "amino_acid_sequence",
    "guide_rna",
    "plasmid_map",
    "construct_sequence",
    "screening_bypass",
    "enhancement_instructions",
}


class UnsafeSynBioInput(ValueError):
    """Raised when input crosses the defence-only product boundary."""


class EvidenceGrade(str, Enum):
    ASSERTED = "E1"
    DOCUMENTED = "E2"
    OPERATIONALLY_EVIDENCED = "E3"
    INDEPENDENTLY_VERIFIED = "E4"
    CONTRADICTED = "CONTRADICTED"


def _required_text(value: object, field: str) -> str:
    text = str(value).strip()
    if not text:
        raise ValueError(f"{field} is required")
    return text


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _text_tuple(value: object, field: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list | tuple):
        raise TypeError(f"{field} must be an array")
    result = tuple(_required_text(item, field) for item in value)
    if len(set(result)) != len(result):
        raise ValueError(f"{field} must not contain duplicates")
    return result


def _json_bool(value: object, field: str) -> bool:
    if not isinstance(value, bool):
        raise TypeError(f"{field} must be a JSON boolean")
    return value


def _walk_strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [
            text
            for key, child in value.items()
            for text in _walk_strings(key) + _walk_strings(child)
        ]
    if isinstance(value, list | tuple):
        return [text for child in value for text in _walk_strings(child)]
    return []


def _assert_safe_text(payload: object) -> None:
    for text in _walk_strings(payload):
        compact = re.sub(r"[\s_-]+", "", text)
        if _SEQUENCE_PATTERN.search(compact):
            raise UnsafeSynBioInput(
                "prohibited genetic-sequence-like content detected"
            )
        if _PEPTIDE_PATTERN.search(compact):
            raise UnsafeSynBioInput(
                "prohibited amino-acid or peptide-like content detected"
            )
        normalized = re.sub(r"[\s_-]+", " ", text.lower())
        if any(phrase in normalized for phrase in _OPERATIONAL_PHRASES):
            raise UnsafeSynBioInput(
                "prohibited operational biological enhancement request"
            )


@dataclass(frozen=True)
class EvidenceItem:
    evidence_id: str
    source_title: str
    source_uri: str
    published_on: date
    source_version: str
    sha256: str
    use_basis: str
    applicable_standard: str
    grade: EvidenceGrade
    human_confirmed: bool = False

    def __post_init__(self) -> None:
        for field in (
            "evidence_id",
            "source_title",
            "source_uri",
            "source_version",
            "use_basis",
            "applicable_standard",
        ):
            _required_text(getattr(self, field), field)
        if not _SHA256_PATTERN.fullmatch(self.sha256):
            raise ValueError("sha256 must be a lowercase 64-character hex digest")
        if self.grade in {
            EvidenceGrade.OPERATIONALLY_EVIDENCED,
            EvidenceGrade.INDEPENDENTLY_VERIFIED,
        } and not self.human_confirmed:
            raise ValueError("E3/E4 evidence requires explicit human confirmation")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> EvidenceItem:
        return cls(
            evidence_id=_required_text(payload.get("evidence_id"), "evidence_id"),
            source_title=_required_text(payload.get("source_title"), "source_title"),
            source_uri=_required_text(payload.get("source_uri"), "source_uri"),
            published_on=date.fromisoformat(
                _required_text(payload.get("published_on"), "published_on")
            ),
            source_version=_required_text(
                payload.get("source_version"), "source_version"
            ),
            sha256=_required_text(payload.get("sha256"), "sha256").lower(),
            use_basis=_required_text(payload.get("use_basis"), "use_basis"),
            applicable_standard=_required_text(
                payload.get("applicable_standard"), "applicable_standard"
            ),
            grade=EvidenceGrade(
                _required_text(payload.get("grade"), "grade").upper()
            ),
            human_confirmed=_json_bool(
                payload.get("human_confirmed", False),
                "evidence.human_confirmed",
            ),
        )


@dataclass(frozen=True)
class ScreeningAttestation:
    claimed: bool
    provider_id: str | None
    evidence_ids: tuple[str, ...]

    @classmethod
    def from_dict(cls, payload: object) -> ScreeningAttestation:
        if not isinstance(payload, dict):
            raise TypeError("screening must be an object")
        if not set(payload) <= {"claimed", "provider_id", "evidence_ids"}:
            raise UnsafeSynBioInput("prohibited or unknown screening fields")
        return cls(
            claimed=_json_bool(payload.get("claimed", False), "screening.claimed"),
            provider_id=_optional_text(payload.get("provider_id")),
            evidence_ids=_text_tuple(
                payload.get("evidence_ids"), "screening.evidence_ids"
            ),
        )


@dataclass(frozen=True)
class SynBioReviewRecord:
    project_id: str
    institution_id: str
    title: str
    jurisdiction: str
    work_category: str
    review_scope: str
    policy_refs: tuple[str, ...]
    screening: ScreeningAttestation
    containment_evidence_ids: tuple[str, ...]
    mitigation_evidence_ids: tuple[str, ...]
    reviewers: tuple[str, ...]
    approval_authority: str
    pause_authority: str
    revocation_authority: str
    dual_use_review_required: bool
    cross_generational_review_required: bool
    external_review_triggers: tuple[str, ...]
    external_review_completed: bool
    external_review_evidence_ids: tuple[str, ...]
    unresolved_questions: tuple[str, ...]
    evidence: tuple[EvidenceItem, ...]
    record_version: str

    def __post_init__(self) -> None:
        for field in (
            "project_id",
            "institution_id",
            "title",
            "jurisdiction",
            "work_category",
            "review_scope",
        ):
            _required_text(getattr(self, field), field)
        SemVer.parse(self.record_version)
        evidence_ids = [item.evidence_id for item in self.evidence]
        if len(set(evidence_ids)) != len(evidence_ids):
            raise ValueError("evidence_id values must be unique")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> SynBioReviewRecord:
        if not isinstance(payload, dict):
            raise TypeError("input JSON must be an object")
        prohibited = sorted(set(payload) & _PROHIBITED_KEYS)
        if prohibited:
            raise UnsafeSynBioInput(
                f"prohibited biological payload or capability fields: "
                f"{', '.join(prohibited)}"
            )
        unknown = sorted(set(payload) - _ALLOWED_KEYS)
        if unknown:
            raise UnsafeSynBioInput(
                f"prohibited or unknown SynBio fields: {', '.join(unknown)}"
            )
        _assert_safe_text(payload)
        evidence = tuple(
            sorted(
                (
                    EvidenceItem.from_dict(item)
                    for item in payload.get("evidence", [])
                ),
                key=lambda item: item.evidence_id,
            )
        )
        return cls(
            project_id=_required_text(payload.get("project_id"), "project_id"),
            institution_id=_required_text(
                payload.get("institution_id"), "institution_id"
            ),
            title=_required_text(payload.get("title"), "title"),
            jurisdiction=_required_text(
                payload.get("jurisdiction"), "jurisdiction"
            ),
            work_category=_required_text(
                payload.get("work_category"), "work_category"
            ),
            review_scope=_required_text(
                payload.get("review_scope"), "review_scope"
            ),
            policy_refs=_text_tuple(payload.get("policy_refs"), "policy_refs"),
            screening=ScreeningAttestation.from_dict(
                payload.get("screening", {})
            ),
            containment_evidence_ids=_text_tuple(
                payload.get("containment_evidence_ids"),
                "containment_evidence_ids",
            ),
            mitigation_evidence_ids=_text_tuple(
                payload.get("mitigation_evidence_ids"),
                "mitigation_evidence_ids",
            ),
            reviewers=_text_tuple(payload.get("reviewers"), "reviewers"),
            approval_authority=str(payload.get("approval_authority", "")).strip(),
            pause_authority=str(payload.get("pause_authority", "")).strip(),
            revocation_authority=str(
                payload.get("revocation_authority", "")
            ).strip(),
            dual_use_review_required=_json_bool(
                payload.get("dual_use_review_required", False),
                "dual_use_review_required",
            ),
            cross_generational_review_required=_json_bool(
                payload.get("cross_generational_review_required", False),
                "cross_generational_review_required",
            ),
            external_review_triggers=_text_tuple(
                payload.get("external_review_triggers"),
                "external_review_triggers",
            ),
            external_review_completed=_json_bool(
                payload.get("external_review_completed", False),
                "external_review_completed",
            ),
            external_review_evidence_ids=_text_tuple(
                payload.get("external_review_evidence_ids"),
                "external_review_evidence_ids",
            ),
            unresolved_questions=_text_tuple(
                payload.get("unresolved_questions"), "unresolved_questions"
            ),
            evidence=evidence,
            record_version=_required_text(
                payload.get("record_version"), "record_version"
            ),
        )

    def canonical_payload(self) -> dict[str, Any]:
        return to_jsonable(self)
