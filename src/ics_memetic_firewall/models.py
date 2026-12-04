from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Any

from ics_cre_os.serialization import to_jsonable
from ics_cre_os.version import SemVer

_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")

_ALLOWED_KEYS = {
    "content_id",
    "institution_id",
    "title",
    "claims",
    "first_observed_at",
    "provenance_assertions",
    "amplification_observations",
    "competing_interpretations",
    "corrections",
    "action_authority",
    "legal_review_authority",
    "correction_route",
    "permitted_actions",
    "method_version",
    "evidence",
    "record_version",
}

_PROHIBITED_KEYS = {
    "truth_score",
    "individual_trust_score",
    "political_loyalty",
    "psychographic_profile",
    "political_affiliation",
    "automatic_removal_decision",
    "collusion_intent_finding",
}

_PERMITTED_ACTIONS = {
    "review",
    "request-comment",
    "publish-correction",
    "escalate",
    "refer-legal",
    "preserve-evidence",
}


class UnsafeMemeticInput(ValueError):
    """Raised when a request crosses the information-integrity boundary."""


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


def _normalized_action(value: object, field: str) -> str:
    text = _required_text(value, field).lower()
    return re.sub(r"[\s_]+", "-", text)


def _strict_bool(value: object | None, field: str, default: bool = False) -> bool:
    if value is None:
        return default
    if type(value) is not bool:
        raise TypeError(f"{field} must be a JSON boolean")
    return value


def _timezone_aware_datetime(value: object, field: str) -> datetime:
    text = _required_text(value, field)
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone offset")
    return parsed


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
        if not isinstance(payload, dict):
            raise TypeError("evidence items must be objects")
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
class ProvenanceAssertion:
    assertion_id: str
    assertion_type: str
    status: str
    evidence_ids: tuple[str, ...]

    @classmethod
    def from_dict(cls, payload: object) -> ProvenanceAssertion:
        if not isinstance(payload, dict):
            raise TypeError("provenance assertions must be objects")
        if not set(payload) <= {
            "assertion_id",
            "assertion_type",
            "status",
            "evidence_ids",
        }:
            raise UnsafeMemeticInput("prohibited or unknown provenance fields")
        return cls(
            assertion_id=_required_text(
                payload.get("assertion_id"), "assertion_id"
            ),
            assertion_type=_required_text(
                payload.get("assertion_type"), "assertion_type"
            ),
            status=_required_text(payload.get("status"), "status"),
            evidence_ids=_text_tuple(payload.get("evidence_ids"), "evidence_ids"),
        )


@dataclass(frozen=True)
class AmplificationObservation:
    platform: str
    observed_at: datetime
    authorized_access: bool
    summary: str
    coordination_signal: str | None
    evidence_ids: tuple[str, ...]

    @classmethod
    def from_dict(cls, payload: object) -> AmplificationObservation:
        if not isinstance(payload, dict):
            raise TypeError("amplification observations must be objects")
        if not set(payload) <= {
            "platform",
            "observed_at",
            "authorized_access",
            "summary",
            "coordination_signal",
            "evidence_ids",
        }:
            raise UnsafeMemeticInput("prohibited or unknown amplification fields")
        evidence_ids = _text_tuple(payload.get("evidence_ids"), "evidence_ids")
        if not evidence_ids:
            raise ValueError("amplification evidence_ids must not be empty")
        return cls(
            platform=_required_text(payload.get("platform"), "platform"),
            observed_at=_timezone_aware_datetime(
                payload.get("observed_at"), "observed_at"
            ),
            authorized_access=_strict_bool(
                payload.get("authorized_access"),
                "authorized_access",
                default=False,
            ),
            summary=_required_text(payload.get("summary"), "summary"),
            coordination_signal=_optional_text(
                payload.get("coordination_signal")
            ),
            evidence_ids=evidence_ids,
        )


@dataclass(frozen=True)
class MemeticReviewRecord:
    content_id: str
    institution_id: str
    title: str
    claims: tuple[str, ...]
    first_observed_at: datetime
    provenance_assertions: tuple[ProvenanceAssertion, ...]
    amplification_observations: tuple[AmplificationObservation, ...]
    competing_interpretations: tuple[str, ...]
    corrections: tuple[str, ...]
    action_authority: str
    legal_review_authority: str
    correction_route: str
    permitted_actions: tuple[str, ...]
    method_version: str
    evidence: tuple[EvidenceItem, ...]
    record_version: str

    def __post_init__(self) -> None:
        for field in (
            "content_id",
            "institution_id",
            "title",
            "method_version",
        ):
            _required_text(getattr(self, field), field)
        SemVer.parse(self.record_version)
        evidence_ids = [item.evidence_id for item in self.evidence]
        if len(set(evidence_ids)) != len(evidence_ids):
            raise ValueError("evidence_id values must be unique")
        assertion_ids = [
            assertion.assertion_id for assertion in self.provenance_assertions
        ]
        if len(set(assertion_ids)) != len(assertion_ids):
            raise ValueError("provenance assertion_id values must be unique")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> MemeticReviewRecord:
        if not isinstance(payload, dict):
            raise TypeError("input JSON must be an object")
        prohibited = sorted(set(payload) & _PROHIBITED_KEYS)
        if prohibited:
            raise UnsafeMemeticInput(
                f"prohibited profiling or enforcement request: "
                f"{', '.join(prohibited)}"
            )
        unknown = sorted(set(payload) - _ALLOWED_KEYS)
        if unknown:
            raise UnsafeMemeticInput(
                f"prohibited or unknown Memetic Firewall fields: "
                f"{', '.join(unknown)}"
            )
        actions = tuple(
            _normalized_action(item, "permitted_actions")
            for item in _text_tuple(
                payload.get("permitted_actions"), "permitted_actions"
            )
        )
        unsupported_actions = sorted(set(actions) - _PERMITTED_ACTIONS)
        if unsupported_actions:
            raise UnsafeMemeticInput(
                "automated enforcement, punishment or unsupported action is "
                "prohibited: "
                + ", ".join(unsupported_actions)
            )
        evidence = tuple(
            sorted(
                (
                    EvidenceItem.from_dict(item)
                    for item in payload.get("evidence", [])
                ),
                key=lambda item: item.evidence_id,
            )
        )
        provenance = tuple(
            sorted(
                (
                    ProvenanceAssertion.from_dict(item)
                    for item in payload.get("provenance_assertions", [])
                ),
                key=lambda item: item.assertion_id,
            )
        )
        observations = tuple(
            sorted(
                (
                    AmplificationObservation.from_dict(item)
                    for item in payload.get("amplification_observations", [])
                ),
                key=lambda item: (item.observed_at, item.platform, item.summary),
            )
        )
        return cls(
            content_id=_required_text(payload.get("content_id"), "content_id"),
            institution_id=_required_text(
                payload.get("institution_id"), "institution_id"
            ),
            title=_required_text(payload.get("title"), "title"),
            claims=_text_tuple(payload.get("claims"), "claims"),
            first_observed_at=_timezone_aware_datetime(
                payload.get("first_observed_at"), "first_observed_at"
            ),
            provenance_assertions=provenance,
            amplification_observations=observations,
            competing_interpretations=_text_tuple(
                payload.get("competing_interpretations"),
                "competing_interpretations",
            ),
            corrections=_text_tuple(payload.get("corrections"), "corrections"),
            action_authority=str(payload.get("action_authority", "")).strip(),
            legal_review_authority=str(
                payload.get("legal_review_authority", "")
            ).strip(),
            correction_route=str(payload.get("correction_route", "")).strip(),
            permitted_actions=actions,
            method_version=_required_text(
                payload.get("method_version"), "method_version"
            ),
            evidence=evidence,
            record_version=_required_text(
                payload.get("record_version"), "record_version"
            ),
        )

    def canonical_payload(self) -> dict[str, Any]:
        return to_jsonable(self)
