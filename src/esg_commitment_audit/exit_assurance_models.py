from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from .models import EvidenceSpan
from .revisability_models import EvidenceGrade, GovernanceScope

ExitDimension = Literal[
    "visibility_notice",
    "control_interruption",
    "portability_substitution",
    "rollback_recovery",
    "accountability",
]

ExitArtifactType = Literal[
    "change_notice_record",
    "incident_record",
    "audit_right_exercise",
    "export_test",
    "deletion_test",
    "substitution_drill",
    "shutdown_drill",
    "rollback_drill",
    "continuity_test",
    "termination_plan",
    "independent_review",
    "agent_registry_snapshot",
    "agent_takeover_drill",
    "credential_revocation_test",
    "agent_state_export",
    "mit_authority_graph",
    "mit_protocol_registry",
    "mit_handoff_bundle",
    "mit_responsibility_chain",
    "mit_control_event_log",
    "mit_adapter_profile",
    "mit_pressure_test_result",
    "other",
]

EXIT_ARTIFACT_LABELS: dict[ExitArtifactType, str] = {
    "change_notice_record": "Change-notice record",
    "incident_record": "Incident record",
    "audit_right_exercise": "Audit/evidence-access exercise",
    "export_test": "Data or artifact export test",
    "deletion_test": "Deletion verification",
    "substitution_drill": "Substitution drill",
    "shutdown_drill": "Shutdown or manual-takeover drill",
    "rollback_drill": "Rollback drill",
    "continuity_test": "Continuity or recovery test",
    "termination_plan": "Termination assistance plan",
    "independent_review": "Independent review",
    "agent_registry_snapshot": "Agent registry snapshot",
    "agent_takeover_drill": "Multi-agent human-takeover drill",
    "credential_revocation_test": "Tool credential revocation test",
    "agent_state_export": "Agent state, trace or evaluation export",
    "mit_authority_graph": "MIT-Arbiter authority and delegation graph",
    "mit_protocol_registry": "MIT-Arbiter collaboration protocol registry",
    "mit_handoff_bundle": "MIT-Arbiter handoff integrity bundle",
    "mit_responsibility_chain": "MIT-Arbiter responsibility-chain record",
    "mit_control_event_log": "MIT-Arbiter control-event or exercise log",
    "mit_adapter_profile": "MIT-Arbiter MCP or A2A adapter profile",
    "mit_pressure_test_result": "MIT-Arbiter pressure-test result",
    "other": "Other",
}


class ExitDocumentSpec(BaseModel):
    path: str
    document_type: Literal[
        "contract",
        "service_terms",
        "policy",
        "model_card",
        "sla",
        "other",
    ] = "other"
    expected_sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")


class ExitArtifactSpec(BaseModel):
    path: str
    artifact_type: ExitArtifactType
    issued_at: date | None = None
    issuer: str | None = None
    supports: list[str] = Field(min_length=1)
    independent: bool = False
    expected_sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")
    note: str | None = None


class ExitAssuranceManifest(BaseModel):
    manifest_version: Literal["1.0"] = "1.0"
    organization: str = Field(min_length=1, max_length=200)
    vendor: str = Field(min_length=1, max_length=200)
    service: str = Field(min_length=1, max_length=200)
    reviewed_at: date
    scope: GovernanceScope = "single_system"
    documents: list[ExitDocumentSpec] = Field(min_length=1)
    artifacts: list[ExitArtifactSpec] = Field(default_factory=list)


class ExitDocumentInventoryItem(BaseModel):
    path: str
    document_type: str
    exists: bool
    byte_count: int | None = None
    actual_sha256: str | None = None
    hash_matches: bool | None = None
    filename: str | None = None
    parse_warnings: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ExitArtifactInventoryItem(BaseModel):
    path: str
    artifact_type: ExitArtifactType
    exists: bool
    byte_count: int | None = None
    actual_sha256: str | None = None
    hash_matches: bool | None = None
    issued_at: date | None = None
    issuer: str | None = None
    independent: bool = False
    supports: list[str]
    eligible_for_operating_evidence: bool
    warnings: list[str] = Field(default_factory=list)


class ExitControlResult(BaseModel):
    key: str
    label: str
    dimension: ExitDimension
    grade: EvidenceGrade
    rationale: str
    written_evidence: list[EvidenceSpan] = Field(default_factory=list)
    supporting_artifacts: list[str] = Field(default_factory=list)
    required_artifacts: list[ExitArtifactType] = Field(default_factory=list)
    recommendation: str
    requires_human_confirmation: bool = False


class ExitDimensionSummary(BaseModel):
    key: ExitDimension
    label: str
    control_count: int
    operationally_evidenced_count: int
    independently_verified_count: int
    documented_only_count: int
    absent_count: int
    contradicted_count: int
    not_assessable_count: int


class ExitAssuranceSummary(BaseModel):
    dimension_count: int
    control_count: int
    documented_count: int
    asserted_count: int
    absent_count: int
    operationally_evidenced_count: int
    independently_verified_count: int
    contradicted_count: int
    not_assessable_count: int
    written_only_high_priority_count: int


class ExitAssuranceReport(BaseModel):
    report_version: str = "0.7.0"
    report_type: Literal["ai-exit-assurance"] = "ai-exit-assurance"
    generated_at: datetime
    organization: str
    vendor: str
    service: str
    reviewed_at: date
    scope: GovernanceScope = "single_system"
    scope_label: str = "Single AI system"
    documents: list[ExitDocumentInventoryItem]
    artifacts: list[ExitArtifactInventoryItem]
    summary: ExitAssuranceSummary
    dimensions: list[ExitDimensionSummary]
    controls: list[ExitControlResult]
    warnings: list[str] = Field(default_factory=list)
    evidence_requests: list[str] = Field(default_factory=list)
    disclaimer: str
