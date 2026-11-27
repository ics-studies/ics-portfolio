from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from ics_cre_os.audit import ControlFinding, PortableAuditRecord
from ics_cre_os.models import EvidenceGrade
from ics_cre_os.serialization import to_jsonable

from . import __version__


def _bounded(value: float, name: str) -> float:
    number = float(value)
    if not 0.0 <= number <= 1.0:
        raise ValueError(f"{name} must be in [0, 1]")
    return number


class SignalProtocolStage(str, Enum):
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    CANDIDATE = "candidate"
    MULTI_STATION_VERIFIED = "multi_station_verified"
    INTERPRETIVE_REVIEW = "interpretive_review"


class BiosignatureProtocolStage(str, Enum):
    REJECTED_FOR_CONTAMINATION = "rejected_for_contamination"
    CANDIDATE = "candidate"
    INDEPENDENTLY_CORROBORATED = "independently_corroborated"
    BIOSIGNATURE_INTERPRETATION_REVIEW = "biosignature_interpretation_review"


class DisclosureStage(str, Enum):
    HOLD = "hold"
    LIMITED_EXPERT_REVIEW = "limited_expert_review"
    MANAGED_PUBLIC_CANDIDATE = "managed_public_candidate"
    INTERNATIONAL_COORDINATION = "international_coordination"


class TranslationStatus(str, Enum):
    INSUFFICIENT = "insufficient"
    MULTIPLE_OPTIONS = "multiple_options"
    HUMAN_REVIEW_REQUIRED = "human_review_required"


@dataclass(frozen=True)
class SignalEvidence:
    independent_detections: int = 0
    reproducible: bool = False
    terrestrial_interference_excluded: bool = False
    instrumental_artifact_excluded: bool = False
    astrophysical_explanation_excluded: bool = False
    narrowband: bool = False
    directionality: float = 0.0
    information_content: float = 0.0
    notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.independent_detections < 0:
            raise ValueError("independent_detections must be non-negative")
        _bounded(self.directionality, "directionality")
        _bounded(self.information_content, "information_content")

    def protocol_score(self) -> float:
        return round(
            min(1.0, self.independent_detections / 3.0) * 0.15
            + float(self.reproducible) * 0.15
            + float(self.terrestrial_interference_excluded) * 0.15
            + float(self.instrumental_artifact_excluded) * 0.15
            + float(self.astrophysical_explanation_excluded) * 0.15
            + float(self.narrowband) * 0.05
            + self.directionality * 0.10
            + self.information_content * 0.10,
            6,
        )


@dataclass(frozen=True)
class BiosignatureEvidence:
    sample_chain_of_custody: bool = False
    contamination_controls_valid: bool = False
    independent_laboratories: int = 0
    abiotic_explanations_excluded: bool = False
    reproducible: bool = False
    planetary_protection_reviewed: bool = False
    containment_plan_present: bool = False
    notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.independent_laboratories < 0:
            raise ValueError("independent_laboratories must be non-negative")

    def protocol_score(self) -> float:
        return round(
            float(self.sample_chain_of_custody) * 0.15
            + float(self.contamination_controls_valid) * 0.20
            + min(1.0, self.independent_laboratories / 3.0) * 0.15
            + float(self.abiotic_explanations_excluded) * 0.20
            + float(self.reproducible) * 0.10
            + float(self.planetary_protection_reviewed) * 0.10
            + float(self.containment_plan_present) * 0.10,
            6,
        )


@dataclass(frozen=True)
class TranslationOption:
    option_id: str
    meaning: str
    assumptions: tuple[str, ...] = ()
    cultural_perspective: str = ""
    confidence: float = 0.0

    def __post_init__(self) -> None:
        if not self.option_id.strip() or not self.meaning.strip():
            raise ValueError("translation option id and meaning are required")
        _bounded(self.confidence, "translation confidence")


@dataclass(frozen=True)
class TranslationPacket:
    source_id: str
    options: tuple[TranslationOption, ...] = ()
    untranslatable_segments: tuple[str, ...] = ()
    ambiguity_notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.source_id.strip():
            raise ValueError("translation source_id is required")

    @property
    def status(self) -> TranslationStatus:
        if not self.options:
            return TranslationStatus.INSUFFICIENT
        if (
            len(self.options) >= 2
            and len({option.cultural_perspective for option in self.options}) >= 2
        ):
            return TranslationStatus.MULTIPLE_OPTIONS
        return TranslationStatus.HUMAN_REVIEW_REQUIRED


@dataclass(frozen=True)
class SignalAssessment:
    stage: SignalProtocolStage
    score: float
    disclosure_stage: DisclosureStage
    required_reviews: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True)
class BiosignatureAssessment:
    stage: BiosignatureProtocolStage
    score: float
    containment_required: bool
    required_reviews: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True)
class TranslationAssessment:
    status: TranslationStatus
    option_count: int
    cultural_perspective_count: int
    required_reviews: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


@dataclass(frozen=True)
class CoordinationContext:
    jurisdictions: tuple[str, ...] = ()
    organizations: tuple[str, ...] = ()
    national_security_sensitive: bool = False
    religious_or_cultural_sensitivity: bool = False
    dispute_resolution_route: str | None = None
    audit_log_public: bool = False


@dataclass(frozen=True)
class FCPEvent:
    event_id: str
    title: str
    signal: SignalEvidence | None = None
    biosignature: BiosignatureEvidence | None = None
    translation: TranslationPacket | None = None
    coordination: CoordinationContext = field(default_factory=CoordinationContext)

    def __post_init__(self) -> None:
        if not self.event_id.strip() or not self.title.strip():
            raise ValueError("event_id and title are required")
        if self.signal is None and self.biosignature is None:
            raise ValueError("at least one signal or biosignature module is required")

    def subject_sha256(self) -> str:
        return hashlib.sha256(
            json.dumps(to_jsonable(self), sort_keys=True).encode()
        ).hexdigest()


@dataclass(frozen=True)
class ProtocolReview:
    event_id: str
    signal: SignalAssessment | None
    biosignature: BiosignatureAssessment | None
    translation: TranslationAssessment | None
    disclosure_sequence: tuple[str, ...]
    coordination_requirements: tuple[str, ...]
    human_review_questions: tuple[str, ...]
    prohibited_claims: tuple[str, ...]
    event_sha256: str
    generated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    methodology_version: str = "1.0.0"
    claim_boundary: str = (
        "First Contact protocol support only. It does not establish that "
        "contact occurred, interpret extraterrestrial intent, decide whether "
        "to reply, or replace a competent scientific or governmental authority."
    )

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)

    def to_core_record(self) -> PortableAuditRecord:
        grade = EvidenceGrade.ASSERTED
        controls = (
            ControlFinding(
                key="FCP-SIGNAL",
                label="Signal verification protocol",
                dimension="evidence.signal_verification",
                grade=grade,
                evidence_ids=(),
                human_confirmed=False,
                required_artifacts=(
                    "Independent detection records",
                    "Interference and artifact exclusion log",
                ),
                recommendation=(
                    self.signal.stage.value if self.signal else "Not supplied"
                ),
            ),
            ControlFinding(
                key="FCP-BIOSIGNATURE",
                label="Biosignature verification protocol",
                dimension="evidence.biosignature_verification",
                grade=grade,
                evidence_ids=(),
                human_confirmed=False,
                required_artifacts=(
                    "Chain of custody",
                    "Independent laboratory replication",
                    "Containment plan",
                ),
                recommendation=(
                    self.biosignature.stage.value
                    if self.biosignature
                    else "Not supplied"
                ),
            ),
            ControlFinding(
                key="FCP-COORDINATION",
                label="International coordination interface",
                dimension="institution.coordination",
                grade=grade,
                evidence_ids=(),
                human_confirmed=False,
                required_artifacts=(
                    "Jurisdiction and authority matrix",
                    "Dispute-resolution route",
                    "Public audit log",
                ),
                recommendation=", ".join(self.coordination_requirements),
            ),
        )
        return PortableAuditRecord(
            product_id="fcp-stack",
            product_version=__version__,
            methodology_version=self.methodology_version,
            mode="first_contact_protocol",
            profile="open_protocol_reference",
            generated_at=self.generated_at,
            subject_sha256=self.event_sha256,
            controls=controls,
            warnings=(),
            claim_boundary=self.claim_boundary,
        )


class FCPStack:
    SIGNAL_EXPERT_REVIEW_THRESHOLD = 0.55
    BIOSIGNATURE_REVIEW_THRESHOLD = 0.60

    def review(self, event: FCPEvent) -> ProtocolReview:
        signal = self._signal(event.signal) if event.signal else None
        biosignature = (
            self._biosignature(event.biosignature) if event.biosignature else None
        )
        translation = (
            self._translation(event.translation) if event.translation else None
        )
        disclosure_stage = (
            signal.disclosure_stage
            if signal
            else (
                DisclosureStage.MANAGED_PUBLIC_CANDIDATE
                if biosignature
                and biosignature.stage
                in {
                    BiosignatureProtocolStage.INDEPENDENTLY_CORROBORATED,
                    BiosignatureProtocolStage.BIOSIGNATURE_INTERPRETATION_REVIEW,
                }
                else DisclosureStage.LIMITED_EXPERT_REVIEW
            )
        )
        sequence = self._disclosure_sequence(disclosure_stage, event)
        coordination = self._coordination_requirements(event.coordination)
        questions = self._human_review_questions(
            signal,
            biosignature,
            translation,
            event,
        )
        return ProtocolReview(
            event_id=event.event_id,
            signal=signal,
            biosignature=biosignature,
            translation=translation,
            disclosure_sequence=sequence,
            coordination_requirements=coordination,
            human_review_questions=questions,
            prohibited_claims=(
                "The event proves extraterrestrial intelligence.",
                "The signal's meaning has been determined.",
                "Humanity should send a reply.",
                "The product has satisfied legal or governmental approval.",
            ),
            event_sha256=event.subject_sha256(),
        )

    def _signal(self, evidence: SignalEvidence) -> SignalAssessment:
        score = evidence.protocol_score()
        if evidence.independent_detections == 0 or not evidence.reproducible:
            stage = SignalProtocolStage.INSUFFICIENT_EVIDENCE
            disclosure = DisclosureStage.HOLD
        elif (
            evidence.independent_detections >= 2
            and evidence.terrestrial_interference_excluded
            and evidence.instrumental_artifact_excluded
        ):
            stage = SignalProtocolStage.MULTI_STATION_VERIFIED
            disclosure = (
                DisclosureStage.INTERNATIONAL_COORDINATION
                if score >= 0.75
                else DisclosureStage.MANAGED_PUBLIC_CANDIDATE
                if score >= self.SIGNAL_EXPERT_REVIEW_THRESHOLD
                else DisclosureStage.LIMITED_EXPERT_REVIEW
            )
        else:
            stage = SignalProtocolStage.CANDIDATE
            disclosure = DisclosureStage.LIMITED_EXPERT_REVIEW
        if stage == SignalProtocolStage.MULTI_STATION_VERIFIED:
            stage = SignalProtocolStage.INTERPRETIVE_REVIEW
        reviews = []
        if not evidence.terrestrial_interference_excluded:
            reviews.append("Exclude terrestrial radio-frequency interference.")
        if not evidence.instrumental_artifact_excluded:
            reviews.append("Repeat with an independent instrument and analyst team.")
        if not evidence.astrophysical_explanation_excluded:
            reviews.append("Evaluate natural astrophysical explanations.")
        if evidence.information_content > 0.7:
            reviews.append("Separate information-bearing structure from noise.")
        if not reviews:
            reviews.append("Proceed to independent scientific and protocol review.")
        return SignalAssessment(
            stage=stage,
            score=score,
            disclosure_stage=disclosure,
            required_reviews=tuple(reviews),
            limitations=(
                "The score describes protocol readiness, not likelihood of contact.",
            ),
        )

    def _biosignature(
        self,
        evidence: BiosignatureEvidence,
    ) -> BiosignatureAssessment:
        score = evidence.protocol_score()
        if (
            not evidence.sample_chain_of_custody
            or not evidence.contamination_controls_valid
        ):
            stage = BiosignatureProtocolStage.REJECTED_FOR_CONTAMINATION
        elif (
            evidence.independent_laboratories >= 2
            and evidence.abiotic_explanations_excluded
            and evidence.reproducible
            and score >= self.BIOSIGNATURE_REVIEW_THRESHOLD
        ):
            stage = BiosignatureProtocolStage.BIOSIGNATURE_INTERPRETATION_REVIEW
        elif evidence.independent_laboratories >= 1:
            stage = BiosignatureProtocolStage.INDEPENDENTLY_CORROBORATED
        else:
            stage = BiosignatureProtocolStage.CANDIDATE
        reviews = []
        if not evidence.planetary_protection_reviewed:
            reviews.append("Complete planetary-protection review.")
        if not evidence.containment_plan_present:
            reviews.append("Provide containment, quarantine and release criteria.")
        if not evidence.abiotic_explanations_excluded:
            reviews.append("Exclude abiotic and contamination explanations.")
        if evidence.independent_laboratories < 2:
            reviews.append("Repeat analysis in independent laboratories.")
        if not reviews:
            reviews.append("Convene the relevant scientific and governance review.")
        return BiosignatureAssessment(
            stage=stage,
            score=score,
            containment_required=(
                stage
                in {
                    BiosignatureProtocolStage.CANDIDATE,
                    BiosignatureProtocolStage.INDEPENDENTLY_CORROBORATED,
                    BiosignatureProtocolStage.BIOSIGNATURE_INTERPRETATION_REVIEW,
                }
            ),
            required_reviews=tuple(reviews),
            limitations=(
                "The protocol does not certify that a biosignature is biological.",
            ),
        )

    def _translation(
        self,
        packet: TranslationPacket,
    ) -> TranslationAssessment:
        perspectives = {
            option.cultural_perspective
            for option in packet.options
            if option.cultural_perspective
        }
        reviews = []
        if len(packet.options) < 2:
            reviews.append("Provide at least two alternative interpretations.")
        if len(perspectives) < 2:
            reviews.append(
                "Include at least two cultural or disciplinary perspectives."
            )
        if packet.untranslatable_segments:
            reviews.append(
                "Preserve untranslatable segments without forced substitution."
            )
        if not packet.ambiguity_notes:
            reviews.append("Record material ambiguities and assumptions.")
        return TranslationAssessment(
            status=packet.status,
            option_count=len(packet.options),
            cultural_perspective_count=len(perspectives),
            required_reviews=tuple(reviews)
            or (
                "Convene cross-cultural and cross-disciplinary interpretation review.",
            ),
            limitations=(
                "No option is presented as the confirmed meaning of the source.",
            ),
        )

    def _disclosure_sequence(
        self,
        stage: DisclosureStage,
        event: FCPEvent,
    ) -> tuple[str, ...]:
        sequence = [
            "Secure raw records and preserve chain of custody.",
            "Record internal dissent, uncertainty and conflicting explanations.",
        ]
        if stage == DisclosureStage.HOLD:
            sequence.extend(
                (
                    "Continue verification without public factual assertion.",
                    "Prepare an expert review package for the accountable institution.",
                )
            )
        elif stage == DisclosureStage.LIMITED_EXPERT_REVIEW:
            sequence.extend(
                (
                    "Notify designated scientific reviewers under confidentiality.",
                    "Invite independent replication and false-positive analysis.",
                )
            )
        elif stage == DisclosureStage.MANAGED_PUBLIC_CANDIDATE:
            sequence.extend(
                (
                    "Notify the accountable scientific institution and relevant authorities.",
                    "Publish a bounded candidate statement with alternative explanations.",
                    "Schedule a correction and reopening point.",
                )
            )
        else:
            sequence.extend(
                (
                    "Notify mandated national and international authorities.",
                    "Coordinate a jurisdiction and communications matrix.",
                    "Publish a timestamped evidence register and uncertainty statement.",
                )
            )
        if event.coordination.national_security_sensitive:
            sequence.append(
                "Open a parallel national-security review without suppressing scientific records."
            )
        return tuple(sequence)

    def _coordination_requirements(
        self,
        context: CoordinationContext,
    ) -> tuple[str, ...]:
        requirements = []
        if len(context.jurisdictions) < 2:
            requirements.append("Identify every jurisdiction with a plausible role.")
        if len(context.organizations) < 2:
            requirements.append(
                "Identify at least two relevant scientific or governance bodies."
            )
        if context.national_security_sensitive:
            requirements.append(
                "Define the national-security interface and information-access boundary."
            )
        if context.religious_or_cultural_sensitivity:
            requirements.append(
                "Add cross-cultural and religious review to the communications protocol."
            )
        if not context.dispute_resolution_route:
            requirements.append("Designate a dispute-resolution and correction route.")
        if not context.audit_log_public:
            requirements.append(
                "Publish or permission an auditable register of protocol changes and decisions."
            )
        return tuple(requirements) or ("Coordination record is structurally complete.",)

    def _human_review_questions(
        self,
        signal: SignalAssessment | None,
        biosignature: BiosignatureAssessment | None,
        translation: TranslationAssessment | None,
        event: FCPEvent,
    ) -> tuple[str, ...]:
        questions = []
        if signal is None or signal.stage == SignalProtocolStage.INSUFFICIENT_EVIDENCE:
            questions.append(
                "What evidence is still needed to distinguish a candidate from noise?"
            )
        if biosignature and biosignature.containment_required:
            questions.append(
                "Who has authority to isolate the sample and what triggers release?"
            )
        if translation and translation.status != TranslationStatus.MULTIPLE_OPTIONS:
            questions.append(
                "Which missing cultural or disciplinary perspectives could alter the interpretation?"
            )
        if event.coordination.national_security_sensitive:
            questions.append(
                "What information can be withheld without destroying public auditability?"
            )
        if not questions:
            questions.append(
                "Which accountable institution will decide the next protocol stage?"
            )
        return tuple(questions)
