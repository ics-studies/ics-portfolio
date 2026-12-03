from __future__ import annotations

import base64
import binascii
import re
from collections import Counter
from datetime import UTC, datetime

from .change_monitor_models import (
    CHANGE_CATEGORY_LABELS,
    AIChangeMonitorReport,
    ChangeCategory,
    ChangeMonitorRequest,
    ChangeMonitorSummary,
    MonitorSnapshotSummary,
    MonitorStatementChange,
)
from .ingest import ingest_bytes
from .models import IngestedDocument
from .revisability_models import (
    GOVERNANCE_SCOPE_LABELS,
    GovernanceScope,
    ReviewProfile,
)
from .revisability_versions import audit_revisability_version_documents

_CATEGORY_PATTERNS: dict[ChangeCategory, re.Pattern[str]] = {
    "material_change_notice": re.compile(
        r"(?:material change|advance notice|prior notice|change notice|"
        r"modify (?:this|these) (?:policy|terms)|notify (?:you|customers))"
        r"|(?:重大变更|变更通知|提前通知|修改本政策|修改这些条款)",
        re.IGNORECASE,
    ),
    "unilateral_modification": re.compile(
        r"(?:sole discretion|at any time|without (?:prior )?notice|reserve the right)"
        r"|(?:自行决定|随时修改|无需通知|保留修改权)",
        re.IGNORECASE,
    ),
    "model_version": re.compile(
        r"(?:model version|model card|system card|checkpoint|release version|"
        r"version identifier|deprecat(?:e|ion))"
        r"|(?:模型版本|模型卡|系统卡|版本号|弃用|停止支持)",
        re.IGNORECASE,
    ),
    "capability_limits": re.compile(
        r"(?:capabilit(?:y|ies)|usage limit|rate limit|restricted use|"
        r"prohibited use|safety filter)"
        r"|(?:能力限制|使用限额|频率限制|限制用途|禁止用途|安全过滤)",
        re.IGNORECASE,
    ),
    "data_use": re.compile(
        r"(?:training data|model training|retention|delete data|data processing|"
        r"input[s]? and output[s]?|feedback data)"
        r"|(?:训练数据|模型训练|数据留存|删除数据|数据处理|输入输出|反馈数据)",
        re.IGNORECASE,
    ),
    "subprocessor_dependency": re.compile(
        r"(?:subprocessor|sub-processor|third-party provider|upstream model|"
        r"cloud provider|model provider)"
        r"|(?:再处理者|次级处理者|第三方供应商|上游模型|云服务商|模型供应商)",
        re.IGNORECASE,
    ),
    "incident_reporting": re.compile(
        r"(?:security incident|safety incident|breach|vulnerability|"
        r"incident report)"
        r"|(?:安全事件|安全漏洞|数据泄露|事件报告|风险事件)",
        re.IGNORECASE,
    ),
    "appeal_human_review_exit": re.compile(
        r"(?:appeal|human review|contest|opt out|exit the service|terminate use)"
        r"|(?:申诉|人工复核|异议|选择退出|退出服务|停止使用)",
        re.IGNORECASE,
    ),
    "suspension_shutdown_rollback": re.compile(
        r"(?:suspend|shutdown|shut down|kill switch|rollback|roll back|"
        r"restore (?:a )?prior version|manual takeover|fallback)"
        r"|(?:暂停|关闭|停机|回滚|恢复旧版本|人工接管|降级|备用方案)",
        re.IGNORECASE,
    ),
    "pricing_service_continuity": re.compile(
        r"(?:price|pricing|fee|renewal|service continuity|discontinu(?:e|ation)|"
        r"end of service)"
        r"|(?:价格|费用|续费|服务连续性|停止服务|终止服务)",
        re.IGNORECASE,
    ),
    "regulatory_audit_rights": re.compile(
        r"(?:audit right|regulator|supervisory authority|compliance report|"
        r"evidence access|inspection right)"
        r"|(?:审计权|监管机构|监管报告|合规报告|证据访问|检查权)",
        re.IGNORECASE,
    ),
    "multi_agent_roles_authority": re.compile(
        r"(?:agent role|agent inventory|delegation graph|authority graph|"
        r"sub-agent|delegate|delegation)"
        r"|(?:智能体角色|智能体清单|委派图|权限图|子智能体|委托给另一个智能体)",
        re.IGNORECASE,
    ),
    "multi_agent_tools_permissions": re.compile(
        r"(?:agent tool|tool permission|credential scope|agent permission|"
        r"tool access)"
        r"|(?:智能体工具|工具权限|凭证范围|智能体权限|工具访问)",
        re.IGNORECASE,
    ),
    "multi_agent_approval_escalation": re.compile(
        r"(?:human approval gate|agent escalation|record dissent|"
        r"human-in-the-loop)"
        r"|(?:人工批准闸门|智能体升级|记录异议|人类在环)",
        re.IGNORECASE,
    ),
    "multi_agent_takeover_rollback": re.compile(
        r"(?:manual takeover|suspend all agents|kill switch|"
        r"rollback.*agent|restore.*agent graph)"
        r"|(?:人工接管|暂停所有智能体|全局急停|回滚智能体|恢复智能体图)",
        re.IGNORECASE,
    ),
}

_CATEGORY_CONTROLS: dict[ChangeCategory, tuple[str, ...]] = {
    "material_change_notice": ("notice", "revision_triggers", "change_log"),
    "unilateral_modification": (
        "revision_authority",
        "stakeholder_participation",
        "protected_clauses",
    ),
    "model_version": ("version_identifier", "prior_version_access"),
    "capability_limits": ("alignment_target", "capability_gate", "notice"),
    "data_use": ("retention", "monitoring_metrics", "refusal_exit"),
    "subprocessor_dependency": ("notice", "change_log", "audit_logs"),
    "incident_reporting": ("notice", "monitoring_metrics", "audit_logs"),
    "appeal_human_review_exit": ("appeal", "explanation", "refusal_exit"),
    "suspension_shutdown_rollback": (
        "rollback_condition",
        "rollback_authority",
        "rollback_evidence",
        "interruptibility",
    ),
    "pricing_service_continuity": ("notice", "revision_triggers", "refusal_exit"),
    "regulatory_audit_rights": ("audit_logs", "independent_oversight"),
    "multi_agent_roles_authority": (
        "multi_agent_inventory",
        "multi_agent_authority_graph",
    ),
    "multi_agent_tools_permissions": ("multi_agent_tool_permissions",),
    "multi_agent_approval_escalation": (
        "multi_agent_human_approval",
        "multi_agent_escalation_dissent",
    ),
    "multi_agent_takeover_rollback": (
        "multi_agent_responsibility_chain",
        "multi_agent_takeover_rollback",
    ),
}

_HIGH_MATERIALITY = {
    "unilateral_modification",
    "data_use",
    "subprocessor_dependency",
    "appeal_human_review_exit",
    "suspension_shutdown_rollback",
    "regulatory_audit_rights",
    "multi_agent_roles_authority",
    "multi_agent_tools_permissions",
    "multi_agent_takeover_rollback",
}

CHANGE_MONITOR_DISCLAIMER = (
    "This report compares customer-approved document snapshots with rule-based "
    "change classification. It identifies textual changes and control prompts; "
    "it does not determine legal effect, supplier intent, operational impact, "
    "approval, compliance or whether a revised control is effective."
)


def _snapshot_summary(
    document: IngestedDocument,
    *,
    collected_at: datetime | None,
    source_url: str | None,
) -> MonitorSnapshotSummary:
    return MonitorSnapshotSummary(
        filename=document.filename,
        extension=document.extension,
        sha256=document.sha256,
        character_count=document.character_count,
        collected_at=collected_at,
        source_url=source_url,
    )


def _categories(text: str) -> list[ChangeCategory]:
    return [
        category
        for category, pattern in _CATEGORY_PATTERNS.items()
        if pattern.search(text)
    ]


def _controls(categories: list[ChangeCategory]) -> list[str]:
    values: list[str] = []
    for category in categories:
        for control in _CATEGORY_CONTROLS[category]:
            if control not in values:
                values.append(control)
    return values


def _materiality(categories: list[ChangeCategory]) -> str:
    if any(category in _HIGH_MATERIALITY for category in categories):
        return "high"
    if categories:
        return "medium"
    return "low"


def monitor_document_versions(
    previous_data: bytes,
    previous_filename: str,
    current_data: bytes,
    current_filename: str,
    *,
    source_id: str,
    source_label: str,
    profile: ReviewProfile = "general",
    scope: GovernanceScope = "single_system",
    previous_collected_at: datetime | None = None,
    current_collected_at: datetime | None = None,
    previous_source_url: str | None = None,
    current_source_url: str | None = None,
) -> AIChangeMonitorReport:
    previous = ingest_bytes(previous_data, previous_filename)
    current = ingest_bytes(current_data, current_filename)
    trace = audit_revisability_version_documents(
        previous,
        current,
        profile=profile,
        scope=scope,
    )

    changes: list[MonitorStatementChange] = []
    for item in trace.statement_changes:
        text = " ".join(
            value
            for value in (
                item.previous.text if item.previous else "",
                item.current.text if item.current else "",
            )
            if value
        )
        categories = _categories(text)
        controls = _controls(categories)
        materiality = _materiality(categories)
        changes.append(
            MonitorStatementChange(
                change_type=item.change_type,
                previous=item.previous,
                current=item.current,
                similarity=item.similarity,
                categories=categories,
                affected_controls=controls,
                materiality=materiality,
                requires_human_review=bool(categories)
                or trace.summary.regressed_count > 0,
            )
        )

    affected_controls: list[str] = []
    for change in changes:
        for control in change.affected_controls:
            if control not in affected_controls:
                affected_controls.append(control)
    for material in trace.material_changes:
        if material.direction == "regressed" and material.key not in affected_controls:
            affected_controls.append(material.key)

    category_counts = Counter(
        category for change in changes for category in change.categories
    )
    summary = ChangeMonitorSummary(
        statement_change_count=len(changes),
        high_materiality_count=sum(change.materiality == "high" for change in changes),
        category_count=len(category_counts),
        affected_control_count=len(affected_controls),
        added_count=sum(change.change_type == "added" for change in changes),
        removed_count=sum(change.change_type == "removed" for change in changes),
        modified_count=sum(change.change_type == "modified" for change in changes),
    )

    warnings: list[str] = []
    if previous.sha256 == current.sha256:
        warnings.append("The two snapshots have identical SHA-256 hashes.")
    if summary.high_materiality_count:
        warnings.append(
            f"{summary.high_materiality_count} statement changes map to "
            "high-materiality control areas."
        )
    if not changes:
        warnings.append("No reviewable statement change was detected.")

    evidence_requests = [
        f"Obtain the owner, approval and effective date for change area "
        f"'{CHANGE_CATEGORY_LABELS[category]}'."
        for category in category_counts
    ]

    return AIChangeMonitorReport(
        generated_at=datetime.now(UTC),
        source_id=source_id,
        source_label=source_label,
        profile=profile,
        scope=scope,
        scope_label=GOVERNANCE_SCOPE_LABELS[scope],
        previous=_snapshot_summary(
            previous,
            collected_at=previous_collected_at,
            source_url=previous_source_url,
        ),
        current=_snapshot_summary(
            current,
            collected_at=current_collected_at,
            source_url=current_source_url,
        ),
        summary=summary,
        changes=changes,
        affected_controls=affected_controls,
        review_trace=trace,
        warnings=list(dict.fromkeys(warnings)),
        evidence_requests=evidence_requests,
        disclaimer=CHANGE_MONITOR_DISCLAIMER,
    )


def monitor_request_documents(
    request: ChangeMonitorRequest,
    *,
    max_snapshot_bytes: int = 10 * 1024 * 1024,
) -> AIChangeMonitorReport:
    def decode(payload) -> bytes:
        try:
            data = base64.b64decode(payload.content_base64, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValueError("Change-monitor snapshot is not valid base64.") from exc
        if len(data) > max_snapshot_bytes:
            raise ValueError("Change-monitor snapshot exceeds the 10 MB limit.")
        if not data:
            raise ValueError("Change-monitor snapshot is empty.")
        return data

    return monitor_document_versions(
        decode(request.previous),
        request.previous.filename,
        decode(request.current),
        request.current.filename,
        source_id=request.source_id,
        source_label=request.source_label,
        profile=request.profile,
        scope=request.scope,
    )
