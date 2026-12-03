from __future__ import annotations

import re
from dataclasses import dataclass

from .models import EvidenceSpan, IngestedDocument
from .revisability_models import (
    EvidenceGrade,
    RevisabilityCheck,
    RevisabilityDimension,
    RevisabilityEvidence,
)

MULTI_AGENT_DIMENSION_LABEL = "Multi-Agent Governance"


@dataclass(frozen=True)
class MultiAgentRule:
    key: str
    label: str
    strong_pattern: re.Pattern[str]
    weak_pattern: re.Pattern[str]
    recommendation: str
    required_artifacts: tuple[str, ...] = ("agent_registry",)


def _pattern(value: str) -> re.Pattern[str]:
    return re.compile(value, re.IGNORECASE)


RULES: tuple[MultiAgentRule, ...] = (
    MultiAgentRule(
        "multi_agent_inventory",
        "Every agent, role and owner is identified",
        _pattern(
            r"(?:agent inventory|agent registry|each agent.*owner|"
            r"agent id.*role)|(?:智能体清单|智能体登记|每个智能体.*负责人)"
        ),
        _pattern(r"(?:agent|multi-agent)|(?:智能体|多智能体)"),
        "Maintain a versioned inventory of agents, roles, owners and model dependencies.",
    ),
    MultiAgentRule(
        "multi_agent_goals",
        "Agent goals and success criteria are explicit",
        _pattern(
            r"(?:agent goal|objective|success criteria|reward specification)"
            r"|(?:智能体目标|目标函数|成功标准|奖励规范)"
        ),
        _pattern(r"(?:goal|objective|success)|(?:目标|成功标准)"),
        "Define each agent's goal, success criteria, constraints and prohibited objectives.",
    ),
    MultiAgentRule(
        "multi_agent_authority_graph",
        "Delegation and authority relationships are documented",
        _pattern(
            r"(?:authority graph|delegation graph|can delegate|delegation authority|"
            r"hierarchy.*agent)|(?:权限图|委派图|授权链|可委派|智能体层级)"
        ),
        _pattern(r"(?:delegate|authority|permission)|(?:委派|权限|授权)"),
        "Record who may delegate, which agents may act, and the limits of each delegation.",
    ),
    MultiAgentRule(
        "multi_agent_conflict_protocol",
        "Goal-conflict resolution protocol is defined",
        _pattern(
            r"(?:conflict resolution|goal conflict|precedence rule|"
            r"arbitration protocol)|(?:冲突解决|目标冲突|优先规则|仲裁协议)"
        ),
        _pattern(r"(?:conflict|arbitration|precedence)|(?:冲突|仲裁|优先)"),
        "Document the conflict-resolution protocol, normative precedence and decision owner.",
    ),
    MultiAgentRule(
        "multi_agent_human_approval",
        "Human approval gates are explicit",
        _pattern(
            r"(?:human approval|human-in-the-loop|required approval|"
            r"approval gate)|(?:人工批准|人类在环|强制审批|审批闸门)"
        ),
        _pattern(r"(?:approval|human review)|(?:批准|审批|人工复核)"),
        "Name the actions that require human approval and the approving role.",
    ),
    MultiAgentRule(
        "multi_agent_escalation_dissent",
        "Escalation and dissent are preserved",
        _pattern(
            r"(?:escalation path|escalation rule|record dissent|disagreement log)"
            r"|(?:升级路径|升级规则|异议记录|分歧日志)"
        ),
        _pattern(r"(?:escalat|dissent|disagree)|(?:升级|异议|分歧)"),
        "Define escalation triggers, recipients and preservation of unresolved dissent.",
    ),
    MultiAgentRule(
        "multi_agent_responsibility_chain",
        "Responsibility attribution is defined",
        _pattern(
            r"(?:responsibility chain|accountable agent|accountable owner|"
            r"causal contribution|decision provenance)"
            r"|(?:责任链|责任智能体|可归责主体|因果贡献|决策来源)"
        ),
        _pattern(r"(?:responsib|accountab)|(?:责任|问责)"),
        "Map actions and outcomes to accountable roles, tools and human approvers.",
    ),
    MultiAgentRule(
        "multi_agent_tool_permissions",
        "Tool permissions and least privilege are defined",
        _pattern(
            r"(?:tool permission|least privilege|allowed tools|"
            r"capability scope|credential scope)"
            r"|(?:工具权限|最小权限|允许工具|能力范围|凭证范围)"
        ),
        _pattern(r"(?:tool|permission|privilege)|(?:工具|权限|特权)"),
        "Specify per-agent tools, data access, credential scope and revocation path.",
    ),
    MultiAgentRule(
        "multi_agent_third_party_effect",
        "Third-party and downstream effects are considered",
        _pattern(
            r"(?:third-party effect|downstream effect|affected party|"
            r"external impact|compensation)"
            r"|(?:第三方影响|下游影响|受影响者|外部影响|补偿)"
        ),
        _pattern(r"(?:third-party|downstream|effect)|(?:第三方|下游|影响)"),
        "Record which delegated actions can affect third parties and who reviews them.",
    ),
    MultiAgentRule(
        "multi_agent_takeover_rollback",
        "Shutdown, takeover and rollback are defined",
        _pattern(
            r"(?:manual takeover|kill switch|suspend all agents|"
            r"rollback.*agent|restore.*agent graph)"
            r"|(?:人工接管|全局急停|暂停所有智能体|回滚智能体|恢复智能体图)"
        ),
        _pattern(r"(?:shutdown|takeover|rollback|suspend)|(?:关闭|接管|回滚|暂停)"),
        "Define whole-graph and per-agent shutdown, human takeover and rollback.",
    ),
)


def _evidence_for_pattern(
    document: IngestedDocument,
    pattern: re.Pattern[str],
) -> list[EvidenceSpan]:
    evidence: list[EvidenceSpan] = []
    for block in document.blocks:
        if block.is_heading or not pattern.search(block.text):
            continue
        evidence.append(
            EvidenceSpan(
                block_id=block.block_id,
                paragraph_index=block.paragraph_index,
                page_number=block.page_number,
                section=block.section,
                source_type=block.source_type,
                table_role=block.table_role,
                text=block.text,
                excerpt=block.text[:420] + ("…" if len(block.text) > 420 else ""),
            )
        )
        if len(evidence) >= 5:
            break
    return evidence


def audit_multi_agent_dimension(
    document: IngestedDocument,
) -> RevisabilityDimension:
    checks: list[RevisabilityCheck] = []
    for rule in RULES:
        strong = _evidence_for_pattern(document, rule.strong_pattern)
        weak = _evidence_for_pattern(document, rule.weak_pattern)
        evidence = [
            RevisabilityEvidence(
                **item.model_dump(),
                evidence_role="technical",
                match_reason="multi-agent governance rule",
            )
            for item in (strong or weak)
        ]
        if strong:
            grade = EvidenceGrade.DOCUMENTED
            rationale = (
                "The document contains a specific multi-agent governance control."
            )
        elif weak:
            grade = EvidenceGrade.ASSERTED
            rationale = (
                "The document refers to the multi-agent control area but does not "
                "define a specific owner, condition or process."
            )
        else:
            grade = EvidenceGrade.ABSENT
            rationale = (
                "The document does not establish this multi-agent governance control."
            )
        checks.append(
            RevisabilityCheck(
                key=rule.key,
                label=rule.label,
                grade=grade,
                rationale=rationale,
                evidence=evidence,
                required_artifacts=list(rule.required_artifacts),
                recommendation=rule.recommendation,
            )
        )
    return RevisabilityDimension(
        key="multi_agent_governance",
        label=MULTI_AGENT_DIMENSION_LABEL,
        checks=checks,
    )
