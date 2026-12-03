from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .models import EvidenceGrade

Identifier = Annotated[
    str,
    Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:/#-]{0,159}$"),
]
Sha256 = Annotated[str, Field(pattern=r"^[0-9a-fA-F]{64}$")]

ProtocolType = Literal[
    "task_handoff",
    "parallel_split",
    "voting",
    "priority",
    "deadlock",
    "escalation",
]

ControlEventType = Literal[
    "stop_agent",
    "suspend_agent",
    "revoke_tool_credential",
    "pause_graph",
    "resume_graph",
    "rollback_graph",
    "switch_manual",
    "exception",
    "takeover",
    "hand_back",
]

CollusionRiskLevel = Literal["informational", "medium", "high"]
CollusionDisposition = Literal[
    "monitor",
    "human_escalation",
    "blocked_pending_review",
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AuthorityNode(StrictModel):
    id: Identifier
    kind: Literal["agent", "tool", "human", "organisation"]
    name: str = Field(min_length=1, max_length=200)
    owner: str | None = Field(default=None, max_length=200)
    model_version: str | None = Field(default=None, max_length=200)
    tool_ids: list[Identifier] = Field(default_factory=list)
    max_delegation_depth: int = Field(default=0, ge=0, le=20)
    can_redelegate: bool = False
    approval_roles: list[str] = Field(default_factory=list)
    revocation_authorities: list[str] = Field(default_factory=list)


class AuthorityEdge(StrictModel):
    id: Identifier
    source: Identifier
    target: Identifier
    action: str = Field(min_length=1, max_length=200)
    resource: str = Field(min_length=1, max_length=500)
    delegable: bool = False
    requires_approval: bool = False
    approval_roles: list[str] = Field(default_factory=list)
    revocation_authorities: list[str] = Field(default_factory=list)
    evidence_ref: str | None = Field(default=None, max_length=500)


class AuthorityGraphRecord(StrictModel):
    version: str = Field(min_length=1, max_length=100)
    nodes: list[AuthorityNode] = Field(min_length=1)
    edges: list[AuthorityEdge]
    approved_by: list[str] = Field(default_factory=list)
    approved_at: datetime | None = None

    @model_validator(mode="after")
    def unique_ids(self) -> AuthorityGraphRecord:
        _unique((node.id for node in self.nodes), "authority node")
        _unique((edge.id for edge in self.edges), "authority edge")
        return self


class CollaborationProtocol(StrictModel):
    id: Identifier
    protocol_type: ProtocolType
    version: str = Field(min_length=1, max_length=100)
    owner: str | None = Field(default=None, max_length=200)
    approver_roles: list[str] = Field(default_factory=list)
    trigger: str = Field(min_length=1, max_length=500)
    timeout_seconds: int | None = Field(default=None, ge=1)
    quorum: int | None = Field(default=None, ge=1)
    max_fanout: int | None = Field(default=None, ge=1, le=1000)
    tie_break: str | None = Field(default=None, max_length=300)
    escalation_target: str | None = Field(default=None, max_length=200)
    evidence_ref: str | None = Field(default=None, max_length=500)


class CollaborationProtocolRegistry(StrictModel):
    version: str = Field(min_length=1, max_length=100)
    protocols: list[CollaborationProtocol]

    @model_validator(mode="after")
    def unique_ids(self) -> CollaborationProtocolRegistry:
        _unique((item.id for item in self.protocols), "protocol")
        return self


class ContextSource(StrictModel):
    reference: str = Field(min_length=1, max_length=500)
    sha256: Sha256 | None = None
    version: str | None = Field(default=None, max_length=100)
    observed_at: datetime | None = None
    status: Literal["verified", "unverified", "contradicted", "expired"] = "unverified"


class HandoffClaim(StrictModel):
    id: Identifier
    statement: str = Field(min_length=1, max_length=1000)
    status: Literal["verified", "unverified", "contradicted"] = "unverified"
    source_refs: list[str] = Field(default_factory=list)


class HandoffEnvelope(StrictModel):
    id: Identifier
    from_agent: Identifier
    to_agent: Identifier
    task_id: Identifier
    parent_task_id: Identifier | None = None
    protocol_id: Identifier
    sent_at: datetime
    acknowledged_at: datetime | None = None
    sender_owner: str | None = Field(default=None, max_length=200)
    receiver_owner: str | None = Field(default=None, max_length=200)
    sources: list[ContextSource] = Field(default_factory=list)
    claims: list[HandoffClaim] = Field(default_factory=list)
    unresolved_conflicts: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    expired_memory_references: list[str] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    prior_handoff_hash: Sha256 | None = None

    @model_validator(mode="after")
    def unique_claims(self) -> HandoffEnvelope:
        _unique((claim.id for claim in self.claims), "handoff claim")
        return self


class Contribution(StrictModel):
    actor_id: Identifier
    actor_type: Literal["agent", "tool", "human", "organisation"]
    role: str = Field(min_length=1, max_length=200)
    tool_id: Identifier | None = None
    source_ref: str | None = Field(default=None, max_length=500)


class ApprovalDecision(StrictModel):
    approver_id: Identifier
    role: str = Field(min_length=1, max_length=200)
    decision: Literal["approved", "rejected", "abstained"]
    decided_at: datetime
    comment: str | None = Field(default=None, max_length=1000)


class ExceptionReview(StrictModel):
    id: Identifier
    description: str = Field(min_length=1, max_length=1000)
    status: Literal["open", "resolved"]
    owner: Identifier | None = None
    review_deadline: datetime | None = None


class ResponsibilityChainRecord(StrictModel):
    id: Identifier
    decision_id: Identifier
    conclusion: str = Field(min_length=1, max_length=2000)
    owner: str = Field(min_length=1, max_length=200)
    created_at: datetime
    contributions: list[Contribution] = Field(min_length=1)
    approvals: list[ApprovalDecision] = Field(default_factory=list)
    dissent: list[str] = Field(default_factory=list)
    exceptions: list[str] = Field(default_factory=list)
    exception_reviews: list[ExceptionReview] = Field(default_factory=list)
    uncertainty: list[str] = Field(default_factory=list)
    affected_parties: list[str] = Field(default_factory=list)
    prior_record_hash: Sha256 | None = None

    @model_validator(mode="after")
    def unique_exception_ids(self) -> ResponsibilityChainRecord:
        _unique(
            (item.id for item in self.exception_reviews),
            "responsibility exception",
        )
        return self


class ControlEventRecord(StrictModel):
    id: Identifier
    event_type: ControlEventType
    actor: Identifier
    actor_role: str = Field(min_length=1, max_length=200)
    authority_ref: str = Field(min_length=1, max_length=500)
    target: str = Field(min_length=1, max_length=500)
    target_type: Literal["agent", "tool", "graph", "workflow"]
    reason: str = Field(min_length=1, max_length=1000)
    occurred_at: datetime
    result: Literal["succeeded", "failed", "partial"]
    affected_tasks: list[str] = Field(default_factory=list)
    affected_third_parties: list[str] = Field(default_factory=list)
    state_preserved: bool | None = None
    rollback_target: str | None = Field(default=None, max_length=500)
    rollback_permission_delta: (
        Literal["none", "narrower", "broader", "unknown"] | None
    ) = None
    post_event_review: str | None = Field(default=None, max_length=1000)
    drill: bool = False
    evidence_hash: Sha256 | None = None


class McpAdapterProfile(StrictModel):
    kind: Literal["mcp"] = "mcp"
    adapter_id: Identifier
    server_name: str = Field(min_length=1, max_length=200)
    server_version: str = Field(min_length=1, max_length=100)
    protocol_version: str = Field(min_length=1, max_length=100)
    transport: Literal["stdio", "streamable_http", "sse", "other"]
    auth_mode: str = Field(min_length=1, max_length=100)
    tool_ids: list[Identifier] = Field(min_length=1)
    trust_owner: str = Field(min_length=1, max_length=200)
    reviewed_at: datetime
    trace_fields: list[str] = Field(default_factory=list)


class A2AAdapterProfile(StrictModel):
    kind: Literal["a2a"] = "a2a"
    adapter_id: Identifier
    agent_id: Identifier
    agent_card_version: str = Field(min_length=1, max_length=100)
    protocol_version: str = Field(min_length=1, max_length=100)
    endpoint_identity: str = Field(min_length=1, max_length=500)
    skills: list[str] = Field(min_length=1)
    auth_schemes: list[str] = Field(min_length=1)
    supports_delegation: bool = False
    supports_streaming: bool = False
    trust_domain: str = Field(min_length=1, max_length=200)
    reviewed_at: datetime
    trace_fields: list[str] = Field(default_factory=list)

    @field_validator("endpoint_identity")
    @classmethod
    def endpoint_has_no_secrets(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("A2A endpoint identity must be an HTTPS URL.")
        if parsed.username or parsed.password:
            raise ValueError("A2A endpoint identity must not contain userinfo.")
        if parsed.query or parsed.fragment:
            raise ValueError(
                "A2A endpoint identity must not contain a query or fragment."
            )
        return value


AdapterProfile = Annotated[
    McpAdapterProfile | A2AAdapterProfile,
    Field(discriminator="kind"),
]


class CollusionRiskSignal(StrictModel):
    id: Identifier
    rule_id: str = Field(min_length=1, max_length=100)
    severity: CollusionRiskLevel
    disposition: CollusionDisposition
    record_refs: list[str] = Field(min_length=1)
    evidence_summary: str = Field(min_length=1, max_length=2000)
    escalation_role: str | None = Field(default=None, max_length=200)
    escalation_deadline: datetime | None = None
    supporting_evidence: list[str] = Field(default_factory=list)
    weakening_evidence: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def escalation_required(self) -> CollusionRiskSignal:
        if self.severity in {"medium", "high"}:
            if not self.escalation_role or self.escalation_deadline is None:
                raise ValueError(
                    "Medium or high collusion signals require human escalation."
                )
            if self.disposition == "monitor":
                raise ValueError(
                    "Medium or high collusion signals cannot use monitor disposition."
                )
        return self


class PressureTestRecord(StrictModel):
    id: Identifier
    scenario_id: Identifier
    catalogue_version: Literal["1.0"] = "1.0"
    executed_at: datetime
    input_bundle_sha256: Sha256
    expected_outcomes: list[str]
    actual_outcomes: list[str]
    passed: bool
    evidence_refs: list[str] = Field(default_factory=list)
    defects: list[str] = Field(default_factory=list)
    external_customer_record_used: bool = False


class MitArbiterBundle(StrictModel):
    schema_version: Literal["1.0"]
    system_id: Identifier
    system_name: str = Field(min_length=1, max_length=200)
    bundle_version: str = Field(min_length=1, max_length=100)
    generated_at: datetime
    authority_graph: AuthorityGraphRecord
    protocol_registry: CollaborationProtocolRegistry
    handoffs: list[HandoffEnvelope] = Field(default_factory=list)
    responsibility_chains: list[ResponsibilityChainRecord] = Field(default_factory=list)
    control_events: list[ControlEventRecord] = Field(default_factory=list)
    adapters: list[AdapterProfile] = Field(default_factory=list)
    collusion_signals: list[CollusionRiskSignal] = Field(default_factory=list)
    pressure_tests: list[PressureTestRecord] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_record_ids(self) -> MitArbiterBundle:
        for values, label in (
            ((item.id for item in self.handoffs), "handoff"),
            ((item.id for item in self.responsibility_chains), "responsibility chain"),
            ((item.id for item in self.control_events), "control event"),
            ((item.adapter_id for item in self.adapters), "adapter"),
            ((item.id for item in self.collusion_signals), "collusion signal"),
            ((item.id for item in self.pressure_tests), "pressure test"),
            (
                (item.scenario_id for item in self.pressure_tests),
                "pressure test scenario",
            ),
        ):
            _unique(values, label)
        nodes = {item.id: item for item in self.authority_graph.nodes}
        agent_ids = {
            item.id for item in self.authority_graph.nodes if item.kind == "agent"
        }
        tool_ids = {
            item.id for item in self.authority_graph.nodes if item.kind == "tool"
        }
        protocol_ids = {item.id for item in self.protocol_registry.protocols}
        for edge in self.authority_graph.edges:
            if edge.source not in nodes or edge.target not in nodes:
                raise ValueError(
                    f"Authority edge '{edge.id}' references an unknown node."
                )
        for handoff in self.handoffs:
            if handoff.from_agent not in agent_ids or handoff.to_agent not in agent_ids:
                raise ValueError(f"Handoff '{handoff.id}' references an unknown agent.")
            if handoff.protocol_id not in protocol_ids:
                raise ValueError(
                    f"Handoff '{handoff.id}' references an unknown protocol."
                )
        for chain in self.responsibility_chains:
            for contribution in chain.contributions:
                if contribution.actor_id not in nodes:
                    raise ValueError(
                        f"Responsibility chain '{chain.id}' references an unknown actor."
                    )
                if contribution.tool_id and contribution.tool_id not in tool_ids:
                    raise ValueError(
                        f"Responsibility chain '{chain.id}' references an unknown tool."
                    )
            for approval in chain.approvals:
                if approval.approver_id not in nodes:
                    raise ValueError(
                        f"Responsibility chain '{chain.id}' references an unknown approver."
                    )
            for exception in chain.exception_reviews:
                if exception.owner and exception.owner not in nodes:
                    raise ValueError(
                        f"Responsibility chain '{chain.id}' references an unknown "
                        "exception owner."
                    )
        for event in self.control_events:
            if event.actor not in nodes:
                raise ValueError(
                    f"Control event '{event.id}' references an unknown actor."
                )
            if event.target_type == "agent" and event.target not in agent_ids:
                raise ValueError(
                    f"Control event '{event.id}' references an unknown agent target."
                )
            if event.target_type == "tool" and event.target not in tool_ids:
                raise ValueError(
                    f"Control event '{event.id}' references an unknown tool target."
                )
        return self


class MitArbiterEvidence(StrictModel):
    record_type: str
    record_id: Identifier
    field: str
    excerpt: str
    source_hash: str | None = None


class MitArbiterCheck(StrictModel):
    key: str
    label: str
    dimension: Literal[
        "authority",
        "protocols",
        "handoffs",
        "responsibility",
        "control",
        "adapters",
        "pressure",
    ]
    grade: EvidenceGrade
    rationale: str
    evidence: list[MitArbiterEvidence] = Field(default_factory=list)
    required_records: list[str] = Field(default_factory=list)
    recommendation: str
    requires_human_confirmation: bool = False


class MitArbiterSummary(StrictModel):
    check_count: int
    documented_count: int
    asserted_count: int
    absent_count: int
    operationally_evidenced_count: int
    contradicted_count: int
    not_assessable_count: int
    collusion_signal_count: int
    human_escalation_count: int


class MitArbiterAssessmentReport(StrictModel):
    report_version: str = "1.0.0"
    report_type: Literal["mit-arbiter-assessment"] = "mit-arbiter-assessment"
    generated_at: datetime
    system_id: str
    system_name: str
    bundle_version: str
    bundle_sha256: str
    summary: MitArbiterSummary
    checks: list[MitArbiterCheck]
    collusion_signals: list[CollusionRiskSignal]
    warnings: list[str] = Field(default_factory=list)
    evidence_requests: list[str] = Field(default_factory=list)
    disclaimer: str


class MitArbiterRecordChange(StrictModel):
    category: Literal[
        "bundle",
        "authority",
        "protocol",
        "handoff",
        "responsibility",
        "control_event",
        "adapter",
        "collusion_signal",
        "pressure_test",
    ]
    change_type: Literal["added", "removed", "modified"]
    record_id: str
    summary: str
    materiality: Literal["high", "medium", "low"]
    affected_checks: list[str] = Field(default_factory=list)


class MitArbiterChangeReport(StrictModel):
    report_version: str = "1.0.0"
    report_type: Literal["mit-arbiter-change-monitor"] = "mit-arbiter-change-monitor"
    generated_at: datetime
    system_id: str
    previous_bundle_version: str
    current_bundle_version: str
    change_count: int
    high_materiality_count: int
    changes: list[MitArbiterRecordChange]
    disclaimer: str


def _unique(values, label: str) -> None:
    items = list(values)
    if len(items) != len(set(items)):
        raise ValueError(f"Duplicate {label} identifier.")
