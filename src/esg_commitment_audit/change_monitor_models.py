from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from .models import EvidenceSpan
from .revisability_models import GovernanceScope, ReviewProfile
from .revisability_versions import VersionTraceReport

ChangeCategory = Literal[
    "material_change_notice",
    "unilateral_modification",
    "model_version",
    "capability_limits",
    "data_use",
    "subprocessor_dependency",
    "incident_reporting",
    "appeal_human_review_exit",
    "suspension_shutdown_rollback",
    "pricing_service_continuity",
    "regulatory_audit_rights",
    "multi_agent_roles_authority",
    "multi_agent_tools_permissions",
    "multi_agent_approval_escalation",
    "multi_agent_takeover_rollback",
]

CHANGE_CATEGORY_LABELS: dict[ChangeCategory, str] = {
    "material_change_notice": "Material-change notice",
    "unilateral_modification": "Unilateral modification or discretion",
    "model_version": "Model or system version",
    "capability_limits": "Capability limits or usage restrictions",
    "data_use": "Data use, retention or training",
    "subprocessor_dependency": "Subprocessor or upstream dependency",
    "incident_reporting": "Incident or security reporting",
    "appeal_human_review_exit": "Appeal, human review or exit",
    "suspension_shutdown_rollback": "Suspension, shutdown or rollback",
    "pricing_service_continuity": "Pricing or service continuity",
    "regulatory_audit_rights": "Regulatory reporting or audit rights",
    "multi_agent_roles_authority": "Agent roles, delegation or authority",
    "multi_agent_tools_permissions": "Agent tools, credentials or permissions",
    "multi_agent_approval_escalation": "Agent approval, dissent or escalation",
    "multi_agent_takeover_rollback": "Agent takeover, suspension or rollback",
}


class MonitorSnapshotSummary(BaseModel):
    filename: str
    extension: str
    sha256: str
    character_count: int
    collected_at: datetime | None = None
    source_url: str | None = None


class MonitorStatementChange(BaseModel):
    change_type: Literal["added", "removed", "modified"]
    previous: EvidenceSpan | None = None
    current: EvidenceSpan | None = None
    similarity: float | None = Field(default=None, ge=0.0, le=1.0)
    categories: list[ChangeCategory] = Field(default_factory=list)
    affected_controls: list[str] = Field(default_factory=list)
    materiality: Literal["high", "medium", "low"] = "low"
    requires_human_review: bool = False


class ChangeMonitorSummary(BaseModel):
    statement_change_count: int
    high_materiality_count: int
    category_count: int
    affected_control_count: int
    added_count: int
    removed_count: int
    modified_count: int


class AIChangeMonitorReport(BaseModel):
    report_version: str = "0.7.0"
    report_type: Literal["ai-revisability-change-monitor"] = (
        "ai-revisability-change-monitor"
    )
    generated_at: datetime
    source_id: str
    source_label: str
    profile: ReviewProfile
    scope: GovernanceScope = "single_system"
    scope_label: str = "Single AI system"
    previous: MonitorSnapshotSummary
    current: MonitorSnapshotSummary
    summary: ChangeMonitorSummary
    changes: list[MonitorStatementChange]
    affected_controls: list[str] = Field(default_factory=list)
    review_trace: VersionTraceReport
    warnings: list[str] = Field(default_factory=list)
    evidence_requests: list[str] = Field(default_factory=list)
    disclaimer: str


class MonitorSourceDefinition(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]{1,79}$")
    label: str = Field(min_length=1, max_length=200)
    url: str | None = None
    path: str | None = None
    profile: ReviewProfile = "general"
    scope: GovernanceScope = "single_system"
    enabled: bool = True


class MonitorSnapshotPayload(BaseModel):
    filename: str = Field(min_length=1, max_length=180)
    content_base64: str = Field(min_length=1)


class ChangeMonitorRequest(BaseModel):
    source_id: str = Field(
        default="remote-source",
        pattern=r"^[a-z0-9][a-z0-9._-]{1,79}$",
    )
    source_label: str = Field(default="Remote source", min_length=1, max_length=200)
    profile: ReviewProfile = "general"
    scope: GovernanceScope = "single_system"
    previous: MonitorSnapshotPayload
    current: MonitorSnapshotPayload


class MonitorSourceConfig(BaseModel):
    version: Literal["1.0"] = "1.0"
    sources: list[MonitorSourceDefinition] = Field(min_length=1)


class MonitorRunItem(BaseModel):
    source_id: str
    label: str
    status: Literal[
        "baseline_created",
        "unchanged",
        "change_detected",
        "failed",
    ]
    current_sha256: str | None = None
    report_path: str | None = None
    error: str | None = None


class MonitorRunResult(BaseModel):
    generated_at: datetime
    state_directory: str
    source_count: int
    baseline_count: int
    unchanged_count: int
    changed_count: int
    failed_count: int
    items: list[MonitorRunItem]
