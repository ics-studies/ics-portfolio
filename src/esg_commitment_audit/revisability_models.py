from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from ics_cre_os.models import EvidenceGrade

from .models import DocumentSummary, EvidenceSpan

REVISABILITY_REPORT_VERSION = "0.7.0"
REVISABILITY_METHODOLOGY_VERSION = "RFP-AI-revisability-document-v0.3.0"

ReviewProfile = Literal[
    "general",
    "news_media",
    "advertising",
    "insurance",
    "industrial_design",
]

GovernanceScope = Literal[
    "single_system",
    "vendor_portfolio",
    "multi_agent",
]

GOVERNANCE_SCOPE_LABELS: dict[GovernanceScope, str] = {
    "single_system": "Single AI system",
    "vendor_portfolio": "Vendor or model portfolio",
    "multi_agent": "Multi-agent system",
}

DocumentKind = Literal[
    "policy",
    "model_card",
    "constitution",
    "regulation",
    "governance_framework",
    "evidence_pack",
    "unknown",
]

DOCUMENT_KIND_LABELS: dict[str, str] = {
    "policy": "Organisational AI policy",
    "model_card": "AI model card",
    "constitution": "AI constitution or charter",
    "regulation": "Law or regulation",
    "governance_framework": "AI governance framework",
    "evidence_pack": "Sealed evidence pack",
    "unknown": "Unclassified governance document",
}

EvidenceRole = Literal[
    "target",
    "authority",
    "revision",
    "version",
    "rollback",
    "affected",
    "monitoring",
    "oversight",
    "technical",
    "limitations",
    "general",
]


class RevisabilityEvidence(EvidenceSpan):
    evidence_role: EvidenceRole = "general"
    match_score: int = 0
    match_reason: str | None = None


class RevisabilityCheck(BaseModel):
    key: str
    label: str
    grade: EvidenceGrade
    rationale: str
    evidence: list[RevisabilityEvidence] = Field(default_factory=list)
    required_artifacts: list[str] = Field(default_factory=list)
    recommendation: str


class RevisabilityDimension(BaseModel):
    key: str
    label: str
    checks: list[RevisabilityCheck]


class RevisabilitySummary(BaseModel):
    dimension_count: int
    check_count: int
    absent_count: int
    asserted_count: int
    documented_count: int
    operationally_evidenced_count: int
    independently_verified_count: int
    contradicted_count: int
    not_assessable_count: int


class RevisabilityReport(BaseModel):
    report_version: str = REVISABILITY_REPORT_VERSION
    report_type: Literal["ai-alignment-revisability"] = "ai-alignment-revisability"
    methodology_version: str = REVISABILITY_METHODOLOGY_VERSION
    generated_at: datetime
    profile: ReviewProfile
    profile_label: str
    document_kind: DocumentKind
    document_kind_label: str
    document: DocumentSummary
    summary: RevisabilitySummary
    dimensions: list[RevisabilityDimension]
    warnings: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    evidence_requests: list[str] = Field(default_factory=list)
    scope: GovernanceScope = "single_system"
    scope_label: str = "Single AI system"
    disclaimer: str
