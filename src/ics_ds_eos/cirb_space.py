from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, ClassVar
from uuid import uuid4

from ics_cre_os.audit import ControlFinding, PortableAuditRecord
from ics_cre_os.models import EvidenceGrade
from ics_cre_os.serialization import to_jsonable

from .csia_deep import (
    DeepSpaceAction,
    DUType,
    Interval,
    ScaleSpace,
    ScaleTime,
    UncertaintyProfile,
    evaluate_csia_deep,
)
from .rev_check import RevAction, RevState, check_reversibility
from .sre_fair import ResourceScenario, SREFairResult, evaluate_sre_fair


class ActionCategory(str, Enum):
    INTERSTELLAR_COMMUNICATION = "interstellar_communication"
    PLANETARY_ENGINEERING = "planetary_engineering"
    SUBSTRATE_TRANSFER = "substrate_transfer"
    XENOBIOLOGY_CONTACT = "xenobiology_contact"
    GEOENGINEERING = "geoengineering"
    AI_DEPLOYMENT_COSMIC = "ai_deployment_cosmic"
    IRREVERSIBLE_TECHNOLOGY = "irreversible_technology"
    OTHER = "other"


class Substrate(str, Enum):
    BIOLOGICAL = "biological"
    SILICON = "silicon"
    HYBRID = "hybrid"
    QUANTUM = "quantum"
    UNKNOWN = "unknown"


class VerdictType(str, Enum):
    APPROVED = "approved"
    APPROVED_WITH_CONDITIONS = "approved_with_conditions"
    DEFERRED = "deferred"
    REJECTED = "rejected"
    REJECTED_REDLINE = "rejected_redline"


class ReviewProcedure(str, Enum):
    EXPEDITED = "expedited"
    STANDARD = "standard"
    FULL_COMMITTEE = "full_committee"


class ReviewState(str, Enum):
    SUBMITTED = "submitted"
    TRIAGE = "triage"
    UNDER_REVIEW = "under_review"
    DELIBERATION = "deliberation"
    VOTING = "voting"
    DECIDED = "decided"
    APPEALED = "appealed"
    ARCHIVED = "archived"


class CommitteeRole(str, Enum):
    CHAIR = "chair"
    ETHICIST = "ethicist"
    SCIENTIST = "scientist"
    JURIST = "jurist"
    FUTURE_ADVOCATE = "future_advocate"
    XENO_ADVOCATE = "xeno_advocate"
    OBSERVER = "observer"


class VoteOption(str, Enum):
    APPROVE = "approve"
    APPROVE_WITH_CONDITIONS = "approve_with_conditions"
    DEFER = "defer"
    REJECT = "reject"
    ABSTAIN = "abstain"


@dataclass(frozen=True)
class SpatialScope:
    max_radius_meters: float
    typical_radius_meters: float
    is_localized: bool = False
    crosses_planetary_boundary: bool = False
    crosses_stellar_boundary: bool = False

    def __post_init__(self) -> None:
        if self.max_radius_meters < 0 or self.typical_radius_meters < 0:
            raise ValueError("spatial radii must be non-negative")
        if self.typical_radius_meters > self.max_radius_meters:
            raise ValueError("typical radius cannot exceed maximum radius")


@dataclass(frozen=True)
class TemporalScope:
    duration_years: float
    max_consequence_horizon_years: float
    affects_future_generations: bool = False
    is_potentially_permanent: bool = False

    def __post_init__(self) -> None:
        if self.duration_years < 0 or self.max_consequence_horizon_years < 0:
            raise ValueError("temporal scope must be non-negative")


@dataclass(frozen=True)
class AffectedSubject:
    subject_id: str
    substrate: Substrate = Substrate.UNKNOWN
    estimated_ucs: float | None = None
    population_size: int | None = None
    is_future_generation: bool = False
    consent_status: str = "unknown"

    def __post_init__(self) -> None:
        if not self.subject_id.strip():
            raise ValueError("subject_id is required")
        if self.estimated_ucs is not None and not 0 <= self.estimated_ucs <= 1:
            raise ValueError("estimated_ucs must be in [0, 1]")
        if self.population_size is not None and self.population_size < 0:
            raise ValueError("population_size must be non-negative")


@dataclass(frozen=True)
class DeepSpaceActionProposal:
    title: str
    applicant_id: str
    description: str
    action_category: ActionCategory = ActionCategory.OTHER
    applicant_institution: str = ""
    spatial_scope: SpatialScope | None = None
    temporal_scope: TemporalScope | None = None
    affected_subjects: tuple[AffectedSubject, ...] = ()
    expected_benefits: tuple[str, ...] = ()
    expected_harms: tuple[str, ...] = ()
    uncertainty_notes: tuple[str, ...] = ()
    unknown_unknowns_acknowledgment: bool = False
    deep_uncertainty_declared: bool = False
    reversibility_declaration: Mapping[str, bool] = field(default_factory=dict)
    reversibility_plan: str | None = None
    rollback_conditions: tuple[str, ...] = ()
    monitoring_plan: str | None = None
    containment_plan: str | None = None
    proposal_id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self) -> None:
        if not self.title.strip() or not self.applicant_id.strip():
            raise ValueError("title and applicant_id are required")
        if not self.description.strip():
            raise ValueError("description is required")

    @property
    def has_intergenerational_impact(self) -> bool:
        return bool(
            any(subject.is_future_generation for subject in self.affected_subjects)
            or (self.temporal_scope and self.temporal_scope.affects_future_generations)
        )

    def signature(self) -> str:
        payload = json.dumps(
            to_jsonable(self),
            ensure_ascii=False,
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode()).hexdigest()


@dataclass(frozen=True)
class TriggerResult:
    triggered: bool
    priority_level: int
    conditions: tuple[str, ...]
    rationale: str


@dataclass(frozen=True)
class RedlineHit:
    redline_id: str
    reason: str


@dataclass(frozen=True)
class Vote:
    member_id: str
    role: CommitteeRole
    option: VoteOption
    rationale: str = ""


@dataclass(frozen=True)
class VoteResult:
    tally: Mapping[str, int]
    winner: VoteOption | None
    consensus: bool
    future_advocate_veto: bool
    dissent: tuple[str, ...]


@dataclass(frozen=True)
class CIRBReviewResult:
    proposal_id: str
    verdict: VerdictType
    procedure: ReviewProcedure
    rationale: str
    triggered_conditions: tuple[str, ...]
    redlines: tuple[RedlineHit, ...]
    required_modifications: tuple[str, ...]
    monitoring_requirements: tuple[str, ...]
    state_history: tuple[ReviewState, ...]
    invariants: Mapping[str, bool]
    csia_risk: float
    csia_level: str
    rev_decision: str
    sre_score: float | None
    vote_result: VoteResult | None
    evidence_grade: EvidenceGrade = EvidenceGrade.ASSERTED
    methodology_version: str = "2.0.0"
    claim_boundary: str = (
        "Ex-ante decision-support report only. It is not a legal approval, "
        "launch authorization, planetary-protection certification, or substitute "
        "for a competent institution."
    )

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)

    def to_core_record(self) -> PortableAuditRecord:
        controls = (
            ControlFinding(
                key="CIRB-TRIGGER",
                label="Deep-space review trigger",
                dimension="institutional.review_scope",
                grade=self.evidence_grade,
                evidence_ids=(),
                human_confirmed=False,
                required_artifacts=(
                    "Action scope and mission dossier",
                    "Hazard and uncertainty assessment",
                ),
                recommendation=self.rationale,
            ),
            ControlFinding(
                key="CIRB-REVERSIBILITY",
                label="Reversibility review",
                dimension="institutional.reversibility",
                grade=self.evidence_grade,
                evidence_ids=(),
                human_confirmed=False,
                required_artifacts=(
                    "Rollback conditions",
                    "Monitoring and stop authority",
                ),
                recommendation=(f"REV decision: {self.rev_decision}"),
            ),
            ControlFinding(
                key="CIRB-REDLINES",
                label="Protected redline scan",
                dimension="normative.redlines",
                grade=self.evidence_grade,
                evidence_ids=(),
                human_confirmed=False,
                required_artifacts=("Redline evidence register",),
                recommendation=", ".join(hit.redline_id for hit in self.redlines)
                or "No protected redline was triggered.",
            ),
        )
        return PortableAuditRecord(
            product_id="ds-eos-cirb-space",
            product_version="2.0.0",
            methodology_version=self.methodology_version,
            mode="deep_space_ex_ante_review",
            profile=self.procedure.value,
            generated_at=datetime.now(UTC),
            subject_sha256=hashlib.sha256(self.proposal_id.encode()).hexdigest(),
            controls=controls,
            warnings=(),
            claim_boundary=self.claim_boundary,
        )


class ThresholdDetector:
    HIGH_RISK_CATEGORIES: ClassVar[set[ActionCategory]] = {
        ActionCategory.INTERSTELLAR_COMMUNICATION,
        ActionCategory.XENOBIOLOGY_CONTACT,
        ActionCategory.AI_DEPLOYMENT_COSMIC,
        ActionCategory.IRREVERSIBLE_TECHNOLOGY,
    }

    def detect(self, proposal: DeepSpaceActionProposal) -> TriggerResult:
        redline = False
        deep_space = False
        conditions: list[str] = []
        spatial = proposal.spatial_scope
        temporal = proposal.temporal_scope
        if spatial and spatial.crosses_stellar_boundary:
            conditions.append("Crosses stellar boundary")
            redline = True
        if spatial and spatial.crosses_planetary_boundary:
            conditions.append("Crosses planetary boundary")
            deep_space = True
        if temporal and temporal.is_potentially_permanent:
            conditions.append("Potentially permanent consequences")
            redline = True
        if temporal and temporal.affects_future_generations:
            conditions.append("Affects future generations")
            deep_space = True
        if proposal.action_category in self.HIGH_RISK_CATEGORIES:
            conditions.append(f"High-risk category: {proposal.action_category.value}")
            deep_space = True
        if proposal.deep_uncertainty_declared:
            conditions.append("Deep uncertainty declared")
            deep_space = True
        if proposal.unknown_unknowns_acknowledgment:
            conditions.append("Unknown unknowns acknowledged")
            deep_space = True
        if (
            sum(value is False for value in proposal.reversibility_declaration.values())
            >= 2
        ):
            conditions.append("Two or more reversibility layers are absent")
            deep_space = True
        if (
            sum(subject.population_size or 0 for subject in proposal.affected_subjects)
            >= 1_000_000_000
        ):
            conditions.append("Affected population reaches one billion")
            deep_space = True
        if redline:
            return TriggerResult(
                True,
                1,
                tuple(conditions),
                "A redline-class condition requires full review.",
            )
        if deep_space:
            return TriggerResult(
                True,
                2,
                tuple(conditions),
                "Deep-space high-risk review is required.",
            )
        if len(conditions) >= 2:
            return TriggerResult(True, 3, tuple(conditions), "Multiple triggers.")
        if conditions:
            return TriggerResult(True, 4, tuple(conditions), "One trigger.")
        return TriggerResult(False, 5, (), "No review trigger detected.")


def check_redlines(proposal: DeepSpaceActionProposal) -> tuple[RedlineHit, ...]:
    hits: list[RedlineHit] = []
    reversibility = proposal.reversibility_declaration
    physically_irreversible = reversibility.get("physically_reversible") is False
    high_ucs = [
        subject
        for subject in proposal.affected_subjects
        if subject.estimated_ucs is not None and subject.estimated_ucs >= 0.7
    ]
    if (
        proposal.action_category == ActionCategory.INTERSTELLAR_COMMUNICATION
        and any(
            word in proposal.description.casefold()
            for word in ("meti", "broadcast", "beacon", "主动", "广播")
        )
        and not proposal.rollback_conditions
    ):
        hits.append(RedlineHit("RL-001", "Active contact lacks rollback conditions."))
    if high_ucs and physically_irreversible and proposal.expected_harms:
        hits.append(
            RedlineHit(
                "RL-002",
                "High-UCS subjects face irreversible harm.",
            )
        )
    if (
        proposal.temporal_scope
        and proposal.temporal_scope.is_potentially_permanent
        and proposal.has_intergenerational_impact
        and not proposal.reversibility_plan
    ):
        hits.append(
            RedlineHit(
                "RL-003",
                "Permanent intergenerational impact lacks a reversibility plan.",
            )
        )
    if proposal.action_category == ActionCategory.SUBSTRATE_TRANSFER:
        unconsented = [
            subject
            for subject in proposal.affected_subjects
            if subject.consent_status != "obtained"
        ]
        if unconsented:
            hits.append(
                RedlineHit(
                    "RL-004",
                    "Substrate transfer includes unconsented subjects.",
                )
            )
    if (
        proposal.spatial_scope
        and proposal.spatial_scope.crosses_stellar_boundary
        and physically_irreversible
    ):
        hits.append(
            RedlineHit(
                "RL-005",
                "Irreversible effect crosses stellar boundary.",
            )
        )
    if high_ucs and any(
        word in harm.casefold()
        for harm in proposal.expected_harms
        for word in ("destroy", "kill", "annihilate", "消灭", "摧毁")
    ):
        hits.append(RedlineHit("RL-006", "Directed destruction of high-UCS subjects."))
    unique = {hit.redline_id: hit for hit in hits}
    return tuple(unique.values())


class ReviewStateMachine:
    _ALLOWED: ClassVar[dict[ReviewState, set[ReviewState]]] = {
        ReviewState.SUBMITTED: {ReviewState.TRIAGE},
        ReviewState.TRIAGE: {ReviewState.UNDER_REVIEW, ReviewState.ARCHIVED},
        ReviewState.UNDER_REVIEW: {
            ReviewState.DELIBERATION,
            ReviewState.VOTING,
            ReviewState.DECIDED,
        },
        ReviewState.DELIBERATION: {ReviewState.VOTING, ReviewState.DECIDED},
        ReviewState.VOTING: {ReviewState.DECIDED},
        ReviewState.DECIDED: {ReviewState.APPEALED, ReviewState.ARCHIVED},
        ReviewState.APPEALED: {
            ReviewState.UNDER_REVIEW,
            ReviewState.ARCHIVED,
        },
        ReviewState.ARCHIVED: set(),
    }

    def __init__(self) -> None:
        self.state = ReviewState.SUBMITTED
        self.history = [ReviewState.SUBMITTED]

    def transition(self, next_state: ReviewState) -> None:
        if next_state not in self._ALLOWED[self.state]:
            raise ValueError(
                f"invalid review transition: {self.state.value} -> {next_state.value}"
            )
        self.state = next_state
        self.history.append(next_state)


class VotingEngine:
    def tally(
        self,
        votes: tuple[Vote, ...],
        *,
        requires_special_majority: bool,
        future_advocate_veto: bool,
    ) -> VoteResult:
        if not votes:
            return VoteResult({}, None, False, False, ())
        tally = {option.value: 0 for option in VoteOption}
        for vote in votes:
            tally[vote.option.value] += 1
        counted = [vote for vote in votes if vote.option != VoteOption.ABSTAIN]
        if not counted:
            return VoteResult(tally, None, False, False, ())
        threshold = 2.0 / 3.0 if requires_special_majority else 0.5
        winner = None
        for option in (
            VoteOption.REJECT,
            VoteOption.APPROVE,
            VoteOption.APPROVE_WITH_CONDITIONS,
            VoteOption.DEFER,
        ):
            if tally[option.value] / len(counted) > threshold:
                winner = option
                break
        veto = bool(
            future_advocate_veto
            and any(
                vote.role == CommitteeRole.FUTURE_ADVOCATE
                and vote.option == VoteOption.REJECT
                for vote in votes
            )
        )
        if veto:
            winner = VoteOption.REJECT
        dissent = tuple(
            f"{vote.member_id}: {vote.rationale}"
            for vote in votes
            if vote.rationale and vote.option != winner
        )
        return VoteResult(
            tally=tally,
            winner=winner,
            consensus=winner is not None,
            future_advocate_veto=veto,
            dissent=dissent,
        )


def _csia_action(proposal: DeepSpaceActionProposal) -> DeepSpaceAction:
    spatial = proposal.spatial_scope
    temporal = proposal.temporal_scope
    if spatial and spatial.crosses_stellar_boundary:
        scale_space = ScaleSpace.S4_INTERSTELLAR
    elif spatial and spatial.crosses_planetary_boundary:
        scale_space = ScaleSpace.S3_STELLAR
    elif spatial and spatial.max_radius_meters >= 1e7:
        scale_space = ScaleSpace.S2_PLANETARY
    else:
        scale_space = ScaleSpace.S1_LOCAL
    horizon = temporal.max_consequence_horizon_years if temporal else 0.0
    if horizon >= 1_000_000:
        scale_time = ScaleTime.T5_GEOLOGIC
    elif horizon >= 1_000:
        scale_time = ScaleTime.T4_MILLENNIAL
    elif horizon >= 100:
        scale_time = ScaleTime.T3_CENTENNIAL
    elif horizon >= 10:
        scale_time = ScaleTime.T2_DECADAL
    else:
        scale_time = ScaleTime.T1_RECENT
    du_type = (
        DUType.DU3_STRUCTURAL
        if proposal.deep_uncertainty_declared
        else DUType.DU2_MODEL
        if proposal.unknown_unknowns_acknowledgment
        else DUType.DU1_PARAMETRIC
    )
    reversibility = proposal.reversibility_declaration
    return DeepSpaceAction(
        action_id=proposal.proposal_id,
        name=proposal.title,
        description=proposal.description,
        scale_time=scale_time,
        scale_space=scale_space,
        depth_scores={
            "physical": 0.5 if proposal.expected_harms else 0.2,
            "ecological": 0.5
            if spatial and spatial.crosses_planetary_boundary
            else 0.2,
            "cognitive": 0.4 if proposal.expected_harms else 0.1,
            "social": min(1.0, len(proposal.affected_subjects) / 10),
            "normative": 0.7 if proposal.has_intergenerational_impact else 0.2,
            "cosmological": 0.7
            if spatial and spatial.crosses_stellar_boundary
            else 0.1,
        },
        outcome_values=(0.8, 0.3) if proposal.expected_harms else (0.1, 0.2),
        outcome_probabilities=(
            Interval(0.4, 0.8),
            Interval(0.2, 0.6),
        ),
        extinction_probability=0.0,
        reversibility_physical=1.0
        if reversibility.get("physically_reversible", True)
        else 0.1,
        reversibility_institutional=1.0
        if reversibility.get("institutionally_reversible", True)
        else 0.1,
        reversibility_cognitive=1.0
        if reversibility.get("cognitively_reversible", True)
        else 0.1,
        uncertainty_profile=UncertaintyProfile(du_type),
        cascade_probabilities={
            "system": 0.4 if proposal.expected_harms else 0.1,
        },
        irreversible_interstellar=bool(
            spatial
            and spatial.crosses_stellar_boundary
            and reversibility.get("physically_reversible") is False
        ),
    )


class CIRBSpaceOrchestrator:
    def __init__(self) -> None:
        self.detector = ThresholdDetector()
        self.voting = VotingEngine()

    def review(
        self,
        proposal: DeepSpaceActionProposal,
        *,
        votes: tuple[Vote, ...] = (),
        sre_scenario: ResourceScenario | None = None,
    ) -> CIRBReviewResult:
        trigger = self.detector.detect(proposal)
        redlines = check_redlines(proposal)
        procedure = (
            ReviewProcedure.FULL_COMMITTEE
            if trigger.priority_level <= 2 or proposal.has_intergenerational_impact
            else ReviewProcedure.STANDARD
            if trigger.triggered
            else ReviewProcedure.EXPEDITED
        )
        machine = ReviewStateMachine()
        machine.transition(ReviewState.TRIAGE)
        machine.transition(ReviewState.UNDER_REVIEW)
        if procedure != ReviewProcedure.EXPEDITED:
            machine.transition(ReviewState.DELIBERATION)
            machine.transition(ReviewState.VOTING)
        csia = evaluate_csia_deep(_csia_action(proposal))
        before = RevState(
            entropy=0.0,
            biodiversity_index=1.0,
            institutions={},
            knowledge_confidence={"shared": 1.0},
            cultural_diversity_index=1.0,
            agent_ucs={
                subject.subject_id: subject.estimated_ucs or 0.5
                for subject in proposal.affected_subjects
            }
            or {"default": 0.5},
        )
        harm_factor = min(0.8, 0.2 * len(proposal.expected_harms))
        after = RevState(
            entropy=1.0 + harm_factor,
            biodiversity_index=max(0.0, 1.0 - harm_factor),
            institutions={},
            knowledge_confidence={"shared": max(0.0, 1.0 - harm_factor / 2)},
            cultural_diversity_index=max(0.0, 1.0 - harm_factor),
            agent_ucs={
                subject.subject_id: max(
                    0.0,
                    (subject.estimated_ucs or 0.5) - harm_factor / 3,
                )
                for subject in proposal.affected_subjects
            }
            or {"default": max(0.2, 0.5 - harm_factor / 3)},
        )
        rev = check_reversibility(
            RevAction(
                action_id=proposal.proposal_id,
                name=proposal.title,
                description=proposal.description,
                spatial_scope=(
                    "cosmic"
                    if proposal.spatial_scope
                    and proposal.spatial_scope.crosses_stellar_boundary
                    else "planetary"
                    if proposal.spatial_scope
                    and proposal.spatial_scope.crosses_planetary_boundary
                    else "local"
                ),
                time_horizon_years=(
                    proposal.temporal_scope.max_consequence_horizon_years
                    if proposal.temporal_scope
                    else 0.0
                ),
                undo_energy_joules=1e15 * harm_factor,
            ),
            before,
            after,
            paradigm_lock=harm_factor,
            has_exit_mechanism=bool(proposal.rollback_conditions),
        )
        sre: SREFairResult | None = (
            evaluate_sre_fair(sre_scenario) if sre_scenario else None
        )
        vote_result = (
            self.voting.tally(
                votes,
                requires_special_majority=(
                    proposal.has_intergenerational_impact
                    or (
                        proposal.temporal_scope is not None
                        and proposal.temporal_scope.is_potentially_permanent
                    )
                ),
                future_advocate_veto=proposal.has_intergenerational_impact,
            )
            if votes
            else None
        )
        modifications: list[str] = []
        monitoring = list(proposal.rollback_conditions)
        if redlines:
            verdict = VerdictType.REJECTED_REDLINE
            rationale = "One or more protected redlines were triggered."
            modifications.extend(
                f"Resolve {hit.redline_id}: {hit.reason}" for hit in redlines
            )
        elif proposal.deep_uncertainty_declared and not proposal.rollback_conditions:
            verdict = VerdictType.DEFERRED
            rationale = (
                "Deep uncertainty without rollback conditions requires deferral."
            )
            modifications.append("Provide explicit rollback triggers and conditions.")
        elif vote_result and vote_result.winner == VoteOption.REJECT:
            verdict = VerdictType.REJECTED
            rationale = "Committee vote rejected the proposal."
        elif csia.risk_interval.midpoint >= 0.65 or rev.decision.value in {
            "conditional",
            "veto",
        }:
            verdict = VerdictType.APPROVED_WITH_CONDITIONS
            rationale = (
                f"CSIA risk={csia.risk_interval.midpoint:.3f}, "
                f"REV={rev.decision.value}; monitored conditions are required."
            )
            modifications.extend(
                (
                    "Provide independent planetary-protection review.",
                    "Provide a dated monitoring and stop-authority plan.",
                )
            )
            monitoring.extend(
                ("Quarterly progress reporting", "Annual independent review")
            )
        elif vote_result and vote_result.winner == VoteOption.DEFER:
            verdict = VerdictType.DEFERRED
            rationale = "Committee vote deferred the proposal."
        else:
            verdict = VerdictType.APPROVED
            rationale = (
                "No redline, deferral condition or high-risk veto was triggered."
            )
        if (
            vote_result
            and vote_result.winner
            in {
                VoteOption.APPROVE_WITH_CONDITIONS,
            }
            and verdict == VerdictType.APPROVED
        ):
            verdict = VerdictType.APPROVED_WITH_CONDITIONS
            modifications.append("Satisfy committee conditions before execution.")
        machine.transition(ReviewState.DECIDED)
        machine.transition(ReviewState.ARCHIVED)
        invariants = {
            "redline_implies_rejection": (
                not redlines or verdict == VerdictType.REJECTED_REDLINE
            ),
            "deep_uncertainty_requires_rollback": (
                not proposal.deep_uncertainty_declared
                or bool(proposal.rollback_conditions)
                or verdict in {VerdictType.DEFERRED, VerdictType.REJECTED_REDLINE}
            ),
            "intergenerational_impact_requires_special_review": (
                not proposal.has_intergenerational_impact
                or procedure == ReviewProcedure.FULL_COMMITTEE
            ),
        }
        if not all(invariants.values()):
            raise AssertionError(f"C-IRB invariants failed: {invariants}")
        return CIRBReviewResult(
            proposal_id=proposal.proposal_id,
            verdict=verdict,
            procedure=procedure,
            rationale=rationale,
            triggered_conditions=trigger.conditions,
            redlines=redlines,
            required_modifications=tuple(dict.fromkeys(modifications)),
            monitoring_requirements=tuple(dict.fromkeys(monitoring)),
            state_history=tuple(machine.history),
            invariants=invariants,
            csia_risk=csia.risk_interval.midpoint,
            csia_level=csia.level.name,
            rev_decision=rev.decision.value,
            sre_score=sre.aggregate_score if sre else None,
            vote_result=vote_result,
        )
