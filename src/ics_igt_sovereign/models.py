from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Any

from ics_cre_os.serialization import to_jsonable
from ics_cre_os.version import SemVer

_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")

_ALLOWED_KEYS = {
    "institution_id",
    "decision_id",
    "title",
    "decision_date",
    "decision_summary",
    "beneficiary_scope",
    "generational_horizon_years",
    "evidence",
    "assumptions",
    "uncertainties",
    "capital_effects",
    "reversibility",
    "authority",
    "disclosures",
    "precedents",
    "record_version",
}

_PROHIBITED_KEYS = {
    "investment_recommendation",
    "fiduciary_opinion",
    "legally_binding_decision",
    "regulatory_certification",
    "future_preference_prediction",
}


class UnsafeIGTInput(ValueError):
    """Raised when a caller attempts to turn IGT into a prohibited authority."""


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


def _strict_bool(value: object | None, field: str, default: bool = False) -> bool:
    if value is None:
        return default
    if type(value) is not bool:
        raise TypeError(f"{field} must be a JSON boolean")
    return value


def _text_tuple(value: object, field: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list | tuple):
        raise TypeError(f"{field} must be an array")
    result = tuple(_required_text(item, field) for item in value)
    if len(set(result)) != len(result):
        raise ValueError(f"{field} must not contain duplicates")
    return result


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
        _strict_bool(self.human_confirmed, "human_confirmed")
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
            human_confirmed=_strict_bool(
                payload.get("human_confirmed"),
                "human_confirmed",
                default=False,
            ),
        )


@dataclass(frozen=True)
class ReversibilityRecord:
    reversible: bool
    rollback_plan: str | None
    exit_plan: str | None
    compensation_route: str | None

    def __post_init__(self) -> None:
        _strict_bool(self.reversible, "reversible")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> ReversibilityRecord:
        if not isinstance(payload, dict):
            raise TypeError("reversibility must be an object")
        return cls(
            reversible=_strict_bool(
                payload.get("reversible"),
                "reversible",
                default=False,
            ),
            rollback_plan=(
                str(payload["rollback_plan"]).strip()
                if payload.get("rollback_plan")
                else None
            ),
            exit_plan=(
                str(payload["exit_plan"]).strip() if payload.get("exit_plan") else None
            ),
            compensation_route=(
                str(payload["compensation_route"]).strip()
                if payload.get("compensation_route")
                else None
            ),
        )


@dataclass(frozen=True)
class AuthorityRecord:
    decision_owner: str
    revision_authority: str
    reviewer: str
    next_review_date: date

    def __post_init__(self) -> None:
        for field in ("decision_owner", "revision_authority", "reviewer"):
            _required_text(getattr(self, field), field)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> AuthorityRecord:
        if not isinstance(payload, dict):
            raise TypeError("authority must be an object")
        return cls(
            decision_owner=_required_text(
                payload.get("decision_owner"), "decision_owner"
            ),
            revision_authority=_required_text(
                payload.get("revision_authority"), "revision_authority"
            ),
            reviewer=_required_text(payload.get("reviewer"), "reviewer"),
            next_review_date=date.fromisoformat(
                _required_text(
                    payload.get("next_review_date"), "next_review_date"
                )
            ),
        )


@dataclass(frozen=True)
class IGTDecisionRecord:
    institution_id: str
    decision_id: str
    title: str
    decision_date: date
    decision_summary: str
    beneficiary_scope: tuple[str, ...]
    generational_horizon_years: float
    evidence: tuple[EvidenceItem, ...]
    assumptions: tuple[str, ...]
    uncertainties: tuple[str, ...]
    capital_effects: dict[str, str]
    reversibility: ReversibilityRecord
    authority: AuthorityRecord
    disclosures: tuple[str, ...]
    precedents: tuple[str, ...]
    record_version: str

    def __post_init__(self) -> None:
        for field in (
            "institution_id",
            "decision_id",
            "title",
            "decision_summary",
        ):
            _required_text(getattr(self, field), field)
        SemVer.parse(self.record_version)
        if self.generational_horizon_years <= 0:
            raise ValueError("generational_horizon_years must be positive")
        evidence_ids = [item.evidence_id for item in self.evidence]
        if len(set(evidence_ids)) != len(evidence_ids):
            raise ValueError("evidence_id values must be unique")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> IGTDecisionRecord:
        if not isinstance(payload, dict):
            raise TypeError("input JSON must be an object")
        prohibited = sorted(set(payload) & _PROHIBITED_KEYS)
        if prohibited:
            raise UnsafeIGTInput(
                f"prohibited IGT output request: {', '.join(prohibited)}"
            )
        unknown = sorted(set(payload) - _ALLOWED_KEYS)
        if unknown:
            raise UnsafeIGTInput(
                f"prohibited or unknown IGT fields: {', '.join(unknown)}"
            )
        capital_effects = payload.get("capital_effects", {})
        if not isinstance(capital_effects, dict):
            raise TypeError("capital_effects must be an object")
        effects = {
            str(key): str(value).strip()
            for key, value in capital_effects.items()
            if str(value).strip()
        }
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
            institution_id=_required_text(
                payload.get("institution_id"), "institution_id"
            ),
            decision_id=_required_text(payload.get("decision_id"), "decision_id"),
            title=_required_text(payload.get("title"), "title"),
            decision_date=date.fromisoformat(
                _required_text(payload.get("decision_date"), "decision_date")
            ),
            decision_summary=_required_text(
                payload.get("decision_summary"), "decision_summary"
            ),
            beneficiary_scope=_text_tuple(
                payload.get("beneficiary_scope"), "beneficiary_scope"
            ),
            generational_horizon_years=float(
                payload.get("generational_horizon_years", 0)
            ),
            evidence=evidence,
            assumptions=_text_tuple(payload.get("assumptions"), "assumptions"),
            uncertainties=_text_tuple(
                payload.get("uncertainties"), "uncertainties"
            ),
            capital_effects=effects,
            reversibility=ReversibilityRecord.from_dict(
                payload.get("reversibility", {})
            ),
            authority=AuthorityRecord.from_dict(payload.get("authority", {})),
            disclosures=_text_tuple(
                payload.get("disclosures"), "disclosures"
            ),
            precedents=_text_tuple(payload.get("precedents"), "precedents"),
            record_version=_required_text(
                payload.get("record_version"), "record_version"
            ),
        )

    def canonical_payload(self) -> dict[str, Any]:
        return to_jsonable(self)
