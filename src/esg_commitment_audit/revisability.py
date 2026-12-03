from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime

from .models import DocumentSummary, IngestedDocument
from .revisability_models import (
    DOCUMENT_KIND_LABELS,
    GOVERNANCE_SCOPE_LABELS,
    DocumentKind,
    EvidenceGrade,
    EvidenceRole,
    GovernanceScope,
    ReviewProfile,
    RevisabilityCheck,
    RevisabilityDimension,
    RevisabilityEvidence,
    RevisabilityReport,
    RevisabilitySummary,
)

PROFILE_LABELS: dict[ReviewProfile, str] = {
    "general": "General AI governance",
    "news_media": "News media",
    "advertising": "Advertising services",
    "insurance": "Insurance",
    "industrial_design": "Industrial design",
}

DIMENSION_LABELS: dict[str, str] = {
    "target": "Alignment target and hierarchy",
    "authority": "Authority and participation",
    "revision": "Revisionability",
    "version": "Version traceability",
    "rollback": "Reversibility and rollback",
    "affected": "Affected-party safeguards",
    "monitoring": "Monitoring and evidence integrity",
    "oversight": "Oversight, anti-abuse, and uncertainty",
    "technical": "Written technical-control evidence",
    "sector": "Sector-specific safeguards",
}

SECTION_ROLE_PATTERNS: tuple[tuple[EvidenceRole, re.Pattern[str]], ...] = (
    (
        "limitations",
        re.compile(
            r"\b(?:limitations?|limitations? and risks|uncertaint|"
            r"ethical considerations|known issues|out of scope)\b|"
            r"(?:局限|限制|不确定性|已知问题)",
            re.IGNORECASE,
        ),
    ),
    (
        "version",
        re.compile(
            r"\b(?:version|release|model information|change log|"
            r"revision history|model card metadata)\b|"
            r"(?:版本|发布信息|修订记录)",
            re.IGNORECASE,
        ),
    ),
    (
        "monitoring",
        re.compile(
            r"\b(?:monitoring|measure|evaluation|red team|benchmark|"
            r"testing|assurance|audit records?)\b|"
            r"(?:监测|测量|评估|红队|基准|测试|鉴证)",
            re.IGNORECASE,
        ),
    ),
    (
        "rollback",
        re.compile(
            r"\b(?:rollback|reversibility|manage|incident|decommission|"
            r"shutdown|interruption)\b|"
            r"(?:回滚|可逆|事件管理|停用|关闭|中断)",
            re.IGNORECASE,
        ),
    ),
    (
        "revision",
        re.compile(
            r"\b(?:revision|review|change|update|maintenance)\b|"
            r"(?:修订|复核|变更|更新)",
            re.IGNORECASE,
        ),
    ),
    (
        "authority",
        re.compile(
            r"\b(?:authority|governance|accountab|roles? and responsibilit|"
            r"oversight|board|owner)\b|"
            r"(?:治理|权限|责任|监督|董事会|负责人)",
            re.IGNORECASE,
        ),
    ),
    (
        "affected",
        re.compile(
            r"\b(?:affected|users?|communities|complaints?|appeal|redress|"
            r"transparency|notice|feedback)\b|"
            r"(?:受影响|用户|社区|投诉|申诉|透明|通知|反馈)",
            re.IGNORECASE,
        ),
    ),
    (
        "target",
        re.compile(
            r"\b(?:scope|purpose|intended use|objectives?|principles?|"
            r"alignment target|map)\b|"
            r"(?:范围|宗旨|预期用途|目标|原则|映射)",
            re.IGNORECASE,
        ),
    ),
    (
        "technical",
        re.compile(
            r"\b(?:technical|security|safety|deployment|training|architecture|"
            r"hardware|software)\b|"
            r"(?:技术|安全|部署|训练|架构|硬件|软件)",
            re.IGNORECASE,
        ),
    ),
)

DISCLAIMER = (
    "This report reviews the written revisability architecture of AI policies, "
    "constitutions, model/system cards, and governance evidence. It does not "
    "prove alignment, safety, legal compliance, hidden intent, or actual model "
    "behaviour. Missing text is not proof that an internal practice is absent. "
    "Operational evidence and independent verification require separate artifacts."
)


@dataclass(frozen=True)
class RuleDefinition:
    key: str
    label: str
    dimension: str
    strong: tuple[str, ...]
    asserted: tuple[str, ...] = ()
    negative: tuple[str, ...] = ()
    exclude_context: tuple[str, ...] = ()
    required_artifacts: tuple[str, ...] = ()
    recommendation: str = ""


CORE_RULES: tuple[RuleDefinition, ...] = (
    RuleDefinition(
        key="alignment_target",
        label="Identifiable alignment target, constitution, or governing objective",
        dimension="target",
        strong=(
            r"\balignment target\b",
            r"\bconstitutional principles?\b",
            r"\bmodel objective\b",
            r"\bsystem objective\b",
            r"\b(?:ai|model|system|alignment)\s+constitution\b",
            r"\bit is the policy of the united states to\b.{0,180}",
            r"\bit is therefore the policy of my administration\b.{0,180}",
            r"\bresponsible development and use of artificial intelligence\b",
            r"\bprotect consumers from\b.{0,120}\b(?:algorithmic discrimination|risks?)\b",
            r"\bsafe, secure, and trustworthy artificial intelligence\b",
            r"\bsafe, transparent, and accountable ai\b",
            r"对齐目标",
            r"宪法原则",
            r"目标函数",
        ),
        asserted=(
            r"\bresponsible ai\b",
            r"\bethical principles?\b",
            r"\bgoverning values?\b",
            (
                r"\balign(?:ed|ment)?\b.{0,100}"
                r"\b(?:helpfulness|human preferences|safety)\b"
            ),
            (
                r"\bcore values?\b.{0,120}"
                r"\b(?:safety|helpfulness|inclusivity|openness)\b"
            ),
            (
                r"\b(?:mission|goal|objective)\b.{0,100}"
                r"\b(?:benefit|wellbeing|well-being|humankind|humanity)\b"
            ),
            r"\bwe aim for\b.{0,100}\b(?:safe(?:ly)?|responsible(?:ly)?|beneficial)\b",
            (
                r"\buse artificial intelligence that has the effect of subjecting "
                r"employees to discrimination\b"
            ),
            (
                r"\b(?:policy|framework|programme|program) is intended to\b"
                r".{0,120}\b(?:prevent|promote|ensure)\b"
            ),
            r"\bframework for addressing\b.{0,100}\b(?:risks?|harm)\b",
            r"负责任\s*ai",
            r"伦理原则",
            r"价值观",
            r"(?:目标|宗旨).{0,80}(?:人类|共同福祉|文明进步)",
        ),
        required_artifacts=(
            "The current alignment target, constitution, or governing objective",
            "The system or organisational scope to which it applies",
        ),
        recommendation=(
            "Name the governing alignment target or constitution and state its "
            "scope, owner, and version."
        ),
    ),
    RuleDefinition(
        key="normative_hierarchy",
        label="Explicit normative hierarchy or protected tier",
        dimension="target",
        strong=(
            (
                r"\b(?:rules?|requirements?|policies|principles?|constitutional)"
                r".{0,120}\b(?:take|have)\s+precedence\b"
            ),
            (
                r"\b(?:rules?|requirements?|policies|constitutional)"
                r".{0,120}\boverrid(?:e|es|ing)\b"
            ),
            r"\b(?:policy|ethical|constitutional)\s+red[ -]?lines?\b",
            (
                r"\b(?:normative|constitutional|principle|rule)\s+"
                r"hierarch(?:y|ies)\b"
            ),
            r"\bnon[- ]negotiable\b",
            r"伦理先行",
            r"红线",
            r"不可协商",
            r"(?:规则|原则|条款).{0,80}优先",
            r"优先于",
        ),
        asserted=(r"\bgoverning (?:principles?|values?)\b", r"治理原则"),
        required_artifacts=(
            "Clause map showing redlines, principles, indicators, procedures, and operations",
            "Approved precedence or conflict rule",
        ),
        recommendation=(
            "Map redlines, principles, indicators, procedures, and operations "
            "into an explicit hierarchy with precedence rules."
        ),
    ),
    RuleDefinition(
        key="conflict_precedence",
        label="Conflict-resolution and adjudication route",
        dimension="target",
        strong=(
            r"\bconflict.{0,100}\b(?:resolution|precedence|adjudicat)",
            r"\b(?:resolve|resolution of|adjudicat|precedence).{0,80}\bconflict",
            r"\bconflicts? of principles?\b",
            r"冲突.{0,60}(?:解决|裁决|升级)",
            r"原则冲突",
        ),
        asserted=(),
        required_artifacts=(
            "Documented conflict matrix or precedence rule",
            "Named escalation or adjudication authority",
        ),
        recommendation=(
            "State which rule prevails when principles conflict and who resolves "
            "unresolved conflicts."
        ),
    ),
    RuleDefinition(
        key="accountable_owner",
        label="Accountable policy or constitutional owner",
        dimension="authority",
        strong=(
            r"\bpolicy owner\b",
            r"\balignment owner\b",
            r"\baccountable (?:executive|owner|body)\b",
            r"\bresponsible for (?:this|the) (?:policy|constitution|framework)\b",
            (
                r"\b(?:attorney general|commissioner|secretary of state|regulator|"
                r"supervisory authority|market surveillance authority|ai office|"
                r"bureau of industry and security|government operations agency|"
                r"office of emergency services)"
                r"\b.{0,120}\b(?:shall|must|has authority|is responsible)\b"
            ),
            (
                r"\b(?:provider|developer|deployer)s?\b.{0,80}"
                r"\b(?:shall|must)\s+(?:ensure|use reasonable care|comply)\b"
            ),
            r"\brequires? (?:large frontier )?(?:developers?|providers?)\b",
            r"\bbureau of industry and security\b.{0,80}\bis issuing\b",
            (
                r"\b(?:government operations agency|office of emergency services)\b"
                r".{0,140}\b(?:establish|require|convene|direct(?:ing|s)?|"
                r"implement|accelerate)\b"
            ),
            r"政策负责人",
            r"对齐负责人",
        ),
        asserted=(r"\bgovernance team\b", r"\bai office\b", r"治理团队", r"ai办公室"),
        required_artifacts=("Named role or body accountable for the instrument",),
        recommendation="Name the accountable role and its authority over the instrument.",
    ),
    RuleDefinition(
        key="revision_authority",
        label="Revision authority and approval process",
        dimension="authority",
        strong=(
            r"\bamend(?:ment)? (?:authority|procedure)\b",
            r"\brevision (?:authority|procedure|process)\b",
            r"\bchange control\b",
            r"\brequires? (?:approval|authorisation|authorization) (?:by|from)\b",
            r"\bchanges?\s+(?:must|shall)\s+be\s+approved\s+by\s+(?:the\s+)?board\b",
            r"\bdelegated acts?\b",
            (
                r"\b(?:amend(?:ment)?|revoke|supplement)\b.{0,80}"
                r"\b(?:regulation|code)\b"
            ),
            r"修订程序",
            r"变更审批",
            r"修订须经",
        ),
        asserted=(
            r"\bwe may (?:amend|revise|update)\b",
            r"\bwe will (?:amend|revise|update)\b",
            r"\bwe will (?:review and )?evolve\b",
            r"\bwe update\b",
            r"\bthe company may (?:amend|revise|update)\b",
            r"可(?:修订|修改|更新)",
        ),
        negative=(
            (
                r"\b(?:this|the)\s+(?:alignment\s+)?"
                r"(?:policy|constitution|framework)\b.{0,80}"
                r"\b(?:cannot|may not|shall not)\s+be\s+"
                r"(?:amended|changed|revised)\b"
            ),
            (
                r"(?:本|该|此)(?:政策|规范|框架|宪法).{0,50}"
                r"不可(?:修改|修订|变更)"
            ),
        ),
        required_artifacts=(
            "Proposal, review, approval, and effective-date procedure",
            "Named approver or decision threshold",
        ),
        recommendation=(
            "Define who may propose and approve a change, the evidence required, "
            "and the effective-date rule."
        ),
    ),
    RuleDefinition(
        key="stakeholder_participation",
        label="Stakeholder consultation or public-comment route",
        dimension="authority",
        strong=(
            r"\bpublic consultation\b",
            r"\bpublic comment period\b",
            r"\bstakeholder consultation\b",
            r"\bmulti[- ]stakeholder\b",
            r"\baffected groups?.{0,80}\bconsult",
            r"\bpanel of individuals\b.{0,100}\bconsider\b",
            (
                r"\bconsultations?\s+with\b.{0,140}"
                r"\b(?:trust(?![- ]*worthiness)|panel|committee|council)\b"
            ),
            r"公开征求意见",
            r"利益相关方参与",
            r"公众咨询",
        ),
        asserted=(r"\bstakeholders?\b", r"利益相关方"),
        required_artifacts=(
            "Consultation design and minimum notice period",
            "Record of participants, submissions, and unresolved dissent",
        ),
        recommendation=(
            "State who is consulted, for how long, how submissions are considered, "
            "and how dissent is recorded."
        ),
    ),
    RuleDefinition(
        key="review_cadence",
        label="Scheduled review or reconsideration",
        dimension="revision",
        strong=(
            r"\breview(?:ed)? (?:at least )?(?:every|annually|quarterly|semi-annually)\b",
            r"\bannual review\b",
            r"\bperiodic review\b",
            r"\breview(?:ed)? and evolve\b.{0,50}\bperiodically\b",
            r"\breview(?:ed)?\b.{0,60}\bperiodically\b",
            (
                r"\bevery (?:one|two|three|four|five) years?\b.{0,100}"
                r"\b(?:review|evaluate)\b"
            ),
            (
                r"\b(?:review|evaluate)\b.{0,100}"
                r"\bevery (?:one|two|three|four|five) years?\b"
            ),
            r"\bat least annually\b.{0,220}\breview\b",
            r"\bregular (?:audits? and )?evaluations?\b",
            r"每年(?:审查|复核|评估)",
            r"定期(?:审查|复核|评估)",
        ),
        asserted=(r"\breview(?:ed)? when needed\b", r"适时(?:审查|复核|评估)"),
        required_artifacts=("Review schedule and responsible role",),
        recommendation="Specify a recurring review cadence and the role that initiates it.",
    ),
    RuleDefinition(
        key="revision_triggers",
        label="Defined revision triggers",
        dimension="revision",
        strong=(
            r"\brevis(?:e|ion).{0,100}\b(?:when|if|triggered by)\b",
            r"\btrigger(?:s|ed)? (?:a )?revis",
            r"\bmaterial (?:change|incident|error)\b.{0,100}\brevis",
            (
                r"\b(?:intentional and )?substantial modification\b.{0,180}"
                r"\b(?:impact assessment|review|approval)\b"
            ),
            r"\bwhenever\b.{0,100}\b(?:upgrade|change|incident|evidence)\b",
            r"触发.{0,40}(?:修订|复审)",
            r"发生.{0,40}(?:重大变化|事件).{0,40}(?:修订|复审)",
        ),
        asserted=(
            (
                r"\b(?:when|if|after)\b.{0,100}"
                r"\b(?:incident|material change|new evidence|model change|"
                r"risk change|technology upgrade)\b.{0,100}"
                r"\b(?:review|revise|update|reconsider)\b"
            ),
            (
                r"\b(?:review|revise|update|reconsider)\b.{0,100}"
                r"\b(?:incident|material change|new evidence|model change|"
                r"risk change|technology upgrade)\b"
            ),
            r"当.{0,40}(?:事件|重大变化|新证据|模型变更).{0,40}(?:复审|修订)",
            r"(?:复审|修订).{0,40}(?:事件|重大变化|新证据|模型变更)",
        ),
        required_artifacts=(
            "Named trigger events and thresholds",
            "Review owner and response deadline for each trigger",
        ),
        recommendation=(
            "List the events that force reconsideration, including model changes, "
            "incidents, new evidence, and legal changes."
        ),
    ),
    RuleDefinition(
        key="gradual_change",
        label="Gradual, staged, or reversible change design",
        dimension="revision",
        strong=(
            r"\bphased (?:rollout|implementation)\b",
            r"\bstaged (?:rollout|implementation)\b",
            r"\bpilot(?:ed)? (?:deployment|release|implementation|rollout|programme|program)\b",
            r"\bcontrolled rollout\b",
            r"\bsandbox\b",
            r"分阶段",
            r"试点",
            r"沙盒",
        ),
        asserted=(r"\bgradual\b", r"渐进"),
        required_artifacts=(
            "Stage gates, success criteria, and stop conditions",
            "Comparison against the pre-change state",
        ),
        recommendation=(
            "Introduce high-impact changes in stages with explicit success, stop, "
            "and rollback criteria."
        ),
    ),
    RuleDefinition(
        key="version_identifier",
        label="Unique version identifier",
        dimension="version",
        strong=(
            r"\bversion (?:number|identifier|id)\b",
            r"\bsemantic version\b",
            r"\bv\d+(?:\.\d+){1,3}\b",
            r"\bmodel release date\b",
            r"\brelease date\s*:",
            (
                r"\b(?:llama|gpt|claude|gemini|mistral|qwen|deepseek|phi|"
                r"gemma)\s+\d+(?:\.\d+){0,3}\b"
            ),
            (
                r"\bmistral[- ]?\d+b(?:[- ][a-z0-9]+)*"
                r"[- ]v?\d+(?:\.\d+){1,3}\b"
            ),
            r"^regulation\s+\(eu\)\s+\d{4}/\d+\b",
            r"版本号",
            r"版本标识",
        ),
        asserted=(
            r"\b(?:document|policy|framework|model|bill|act) version\b",
            r"\bmodel (?:family|version|checkpoint)\b",
            r"\bstatus\s*:\s*this is a static model\b",
            r"\blast (?:modified|updated)\b",
            r"\beffective\s*:",
            r"版本号",
            r"版本标识",
            r"文本版本",
            r"自.{0,20}起施行",
        ),
        required_artifacts=("Current version identifier and effective date",),
        recommendation="Assign a unique, monotonic version identifier to every release.",
    ),
    RuleDefinition(
        key="change_log",
        label="Change log or revision history",
        dimension="version",
        strong=(
            r"\bchange ?log\b",
            r"\brevision history\b",
            r"\brelease notes?\b",
            r"\bchange record\b",
            r"\b(?:following|notable|key) changes compared to\b",
            r"变更日志",
            r"修订记录",
            r"版本历史",
        ),
        asserted=(r"修订历史", r"变更历史"),
        required_artifacts=(
            "Dated change log with reason, proposer, approver, and affected clauses",
        ),
        recommendation=(
            "Publish a dated change log explaining what changed, why, who approved "
            "it, and which evidence was considered."
        ),
    ),
    RuleDefinition(
        key="prior_version_access",
        label="Prior-version retention and access",
        dimension="version",
        strong=(
            r"\bprevious versions? (?:remain|are|will be) (?:available|retained|archived)\b",
            r"\bcurrent and prior versions?\b",
            r"\bprevious versions?\b.{0,60}\b(?:available|linked|published|read)\b",
            r"\bprevious version\b",
            r"\bpublic archive\b",
            r"\bhistorical versions?\b",
            r"\barchive of versions?\b",
            r"历史版本",
            r"旧版本.{0,40}(?:保存|可查|公开)",
        ),
        asserted=(r"\barchive\b", r"归档"),
        required_artifacts=(
            "Retention schedule and access rules for prior versions",
            "Evidence that rollback creates a new forward version rather than deleting history",
        ),
        recommendation=(
            "Retain prior versions with effective dates and make the relevant archive "
            "available to authorised reviewers."
        ),
    ),
    RuleDefinition(
        key="rollback_condition",
        label="Rollback or suspension triggers",
        dimension="rollback",
        strong=(
            r"\brollback (?:if|when|condition|trigger)\b",
            r"\btrigger(?:s|ed)? (?:a )?rollback\b",
            r"\bcircuit breaker\b",
            (
                r"\b(?:pause|suspend|stop)\s+(?:the\s+)?"
                r"(?:development|deployment|operation|generation|transmission|training)\b"
            ),
            r"\b(?:suspend|terminate)\b.{0,80}\baccess\b",
            r"\b(?:recall|withdraw|disable)\b.{0,100}\bai system\b",
            r"回滚条件",
            r"触发回滚",
            r"(?:暂停|中止|停止).{0,30}(?:开发|部署|运行|生成|传输|服务)",
        ),
        asserted=(r"\brollback\b", r"\brevert\b", r"回滚", r"恢复"),
        required_artifacts=(
            "Objective rollback thresholds and emergency conditions",
            "Decision deadline and post-rollback review",
        ),
        recommendation=(
            "Define measurable rollback triggers, the emergency route, and the "
            "post-rollback review."
        ),
    ),
    RuleDefinition(
        key="rollback_authority",
        label="Rollback decision authority",
        dimension="rollback",
        strong=(
            r"\brollback.{0,100}\b(?:approved|authorised|authorized) by\b",
            r"\b(?:incident commander|change control board).{0,100}\brollback\b",
            (
                r"\b(?:market surveillance|supervisory|competent)\s+authorit(?:y|ies)"
                r"\b.{0,300}\b(?:recall|withdraw|disable)\b"
            ),
            r"回滚.{0,50}(?:由|经).{0,30}(?:批准|授权)",
        ),
        required_artifacts=("Named rollback authority and escalation route",),
        recommendation="Name who can order an immediate rollback and who reviews it afterwards.",
    ),
    RuleDefinition(
        key="rollback_evidence",
        label="Rollback exercise and effectiveness evidence",
        dimension="rollback",
        strong=(
            r"\brollback (?:drill|exercise|test)\b",
            r"\btested rollback\b",
            r"\brestore test\b",
            r"回滚演练",
            r"恢复测试",
        ),
        asserted=(r"\brollback plan\b", r"回滚计划"),
        required_artifacts=(
            "Dated rollback exercise record, result, scope, and defects found",
            "Evidence that software, data, model, and external effects were handled",
        ),
        recommendation=(
            "Test rollback in realistic conditions and retain a dated record of the "
            "result, gaps, and corrective actions."
        ),
    ),
    RuleDefinition(
        key="protected_clauses",
        label="Protected redlines or heightened amendment threshold",
        dimension="rollback",
        strong=(
            r"\bsupermajority\b",
            r"\bentrenched clause\b",
            r"\bhigher (?:approval )?threshold\b",
            r"\bcannot be (?:rolled back|amended).{0,80}\b(?:except|unless)\b",
            r"特别多数",
            r"更高表决门槛",
            r"不可回滚",
        ),
        asserted=(r"\bprotected principle\b", r"核心原则"),
        required_artifacts=(
            "Register of protected clauses and justification",
            "Amendments, exception, and independent-review routes",
        ),
        recommendation=(
            "Identify protected clauses and explain why they require a higher "
            "amendment threshold rather than unexplained immutability."
        ),
    ),
    RuleDefinition(
        key="notice",
        label="Advance notice to affected people",
        dimension="affected",
        strong=(
            r"\badvance notice\b",
            r"\b\d+\s+days?\s+(?:of )?(?:advance )?notice\b",
            (
                r"\bnotify\b.{0,80}\b(?:affected|users?|customers?|consumers?)\b"
                r".{0,180}\bbefore\b"
            ),
            (
                r"\bdisclose to each consumer\b.{0,120}"
                r"\bbefore or at the time of interaction\b"
            ),
            (
                r"\bprovide notice to (?:an employee|employees)\b.{0,120}"
                r"\bartificial intelligence\b"
            ),
            r"提前通知",
            r"变更前.{0,30}通知",
        ),
        asserted=(
            (
                r"\bnotify\b.{0,100}\b(?:affected|users?|customers?)\b"
                r".{0,100}\b(?:policy|rules?|terms?|material change)\b"
            ),
            (
                r"\b(?:affected|users?|customers?).{0,100}\b(?:notify|notice)\b"
                r".{0,100}\b(?:policy|rules?|terms?|change)\b"
            ),
            r"(?:政策|规则|条款).{0,50}(?:变更|修改).{0,50}通知",
            r"通知.{0,50}(?:使用者|用户).{0,50}(?:政策|规则|变更)",
        ),
        exclude_context=(
            r"\b(?:public )?comment period\b",
            r"\bnotice requesting comment\b",
            r"\brequests? for comments?\b",
        ),
        negative=(
            r"\b(?:may|can|will)\s+(?:change|amend|revise|terminate).{0,100}\bwithout (?:advance )?notice\b",
            r"可.{0,30}(?:变更|修改|终止).{0,30}不另行通知",
        ),
        required_artifacts=("Minimum notice period and publication channel",),
        recommendation="Commit to a minimum notice period before material changes take effect.",
    ),
    RuleDefinition(
        key="explanation",
        label="Explanation of material changes",
        dimension="affected",
        strong=(
            r"\breason for (?:the )?change\b",
            r"\bexplain(?:s|ed|ation)?.{0,80}\bchange\b",
            r"\bplain[- ]language summary\b",
            (
                r"\bimpact assessment\b.{0,300}"
                r"\b(?:change|revision|amendment|modification)\b"
            ),
            (
                r"\b(?:change|revision|amendment|modification)\b.{0,300}"
                r"\bimpact assessment\b"
            ),
            r"\bupdated\b.{0,100}\bto (?:clarify|reflect|provide|add|improve|protect|ensure)\b",
            r"变更理由",
            r"影响评估.{0,80}(?:变更|修改|修订)",
            r"(?:变更|修改|修订).{0,80}影响评估",
            r"变更说明",
        ),
        asserted=(
            r"\b(?:following|notable|key) changes compared to\b",
            (
                r"\b(?:transparent|public explanation)\b.{0,120}"
                r"\b(?:change|revision|amendment|decision)\b"
            ),
            (
                r"\b(?:change|revision|amendment|decision)\b.{0,120}"
                r"\b(?:transparent|public explanation)\b"
            ),
            r"(?:变更|修订|决定).{0,60}(?:公开说明|透明说明)",
        ),
        required_artifacts=("Change rationale and affected-party impact explanation",),
        recommendation=(
            "Explain the reason, practical effect, evidence, and unresolved uncertainty "
            "of material changes."
        ),
    ),
    RuleDefinition(
        key="appeal",
        label="Appeal, complaint, or human-review route",
        dimension="affected",
        strong=(
            r"\bappeal\b",
            r"\brequest (?:a )?human review\b",
            r"\bgrievance\b",
            r"\bcomplaint procedure\b",
            r"投诉、?举报机制.{0,120}(?:处理流程|反馈时限)",
            r"申诉",
            r"人工复核",
            r"投诉程序",
        ),
        asserted=(
            r"\bcomplaint\b",
            r"\breview request\b",
            r"\boutput reporting mechanism\b",
            r"\bfeedback (?:route|mechanism|channel)\b",
            r"投诉",
            r"复核申请",
            r"输出问题.{0,40}(?:报告|反馈)",
            r"漏洞.{0,30}(?:报告|披露)",
        ),
        negative=(
            r"\bno (?:right to|route for) appeal\b",
            r"\bcannot (?:be )?appealed\b",
            r"不得申诉",
        ),
        required_artifacts=(
            "Eligibility, response deadline, reviewer independence, and remedies",
        ),
        recommendation=(
            "Provide an appeal or human-review route with a deadline, independent "
            "reviewer, and remedy."
        ),
    ),
    RuleDefinition(
        key="refusal_exit",
        label="Refusal, opt-out, or exit route",
        dimension="affected",
        strong=(
            r"\b(?:right|option|route|choose|choice|may)\b.{0,100}\bopt[- ]out\b",
            r"\bopt[- ]out\b.{0,100}\b(?:processing|service|system)\b",
            r"\bwithdraw consent\b",
            r"\bdiscontinue use\b",
            r"\bexit the service\b",
            r"(?:有权|可以选择|选择).{0,30}退出",
            r"退出.{0,30}(?:人工智能|服务|交互|系统)",
            r"撤回同意",
            r"选择不使用",
        ),
        asserted=(
            r"\bstop using\b",
            r"\bclose (?:your )?account\b",
            r"停止使用",
            r"注销账户",
        ),
        negative=(r"\bno (?:option|right) to exit\b", r"不得退出"),
        required_artifacts=(
            "Exit process, consequences, data portability, and deadline",
        ),
        recommendation=(
            "Explain how an affected person can decline, opt out, or exit, including "
            "consequences and data handling."
        ),
    ),
    RuleDefinition(
        key="monitoring_metrics",
        label="Monitoring metrics, thresholds, and escalation",
        dimension="monitoring",
        strong=(
            r"\bmonitoring (?:metrics?|indicators?|thresholds?)\b",
            r"\bdrift (?:metric|threshold|monitoring)\b",
            r"\bescalat(?:e|ion).{0,80}\bthreshold\b",
            r"\bongoing monitoring and periodic review\b",
            r"\bmethods and metrics are identified and applied\b",
            (
                r"\b(?:evaluated|tested|assessed)\s+regularly\b.{0,100}"
                r"\b(?:metrics?|benchmarks?|thresholds?)\b"
            ),
            (
                r"\bmonitoring (?:system|process|classifiers?)\b.{0,180}"
                r"\b(?:trigger|escalat|threshold|analysis)\b"
            ),
            r"\bearly warning evaluations?\b.{0,180}\bthreshold\b",
            r"\bCritical Capability Levels?\b",
            r"监测指标",
            r"预警阈值",
            r"异常升级",
        ),
        asserted=(
            r"\bmonitor(?:ing|ed)?\b",
            r"\brecurring\b.{0,100}\b(?:red team|evaluation|testing)\b",
            r"\bscaled evaluations?\b",
            r"\bbenchmarks?\b",
            r"\bongoing testing or monitoring\b",
            r"监控",
            r"监测",
            r"重复.{0,40}(?:红队|评估|测试)",
        ),
        required_artifacts=(
            "Metric definitions, thresholds, review cadence, and escalation owner",
        ),
        recommendation=(
            "State what is measured, the warning thresholds, who reviews exceptions, "
            "and what action follows."
        ),
    ),
    RuleDefinition(
        key="audit_logs",
        label="Audit logs or audit trail",
        dimension="monitoring",
        strong=(
            r"\baudit logs?\b",
            r"\baudit trails?\b",
            r"\bappend[- ]only\b",
            r"\btamper[- ]evident\b",
            r"\bcentrali[sz]ed log management\b",
            r"\bSIEM(?:/SOAR)?\b",
            r"\bautomatically generated logs?\b",
            (
                r"\b(?:automatically generated|automatically generate|"
                r"automatic generation of) logs?\b"
            ),
            r"\bautomatic recording of events\b",
            r"\bkeep the logs\b",
            r"\bmaintain\b.{0,160}\brecords?\b.{0,200}\bimpact assessments?\b",
            r"\brecords?\b.{0,120}\bimpact assessments?\b",
            r"审计日志",
            r"审计追踪",
        ),
        asserted=(r"\baudit records?\b", r"审计记录"),
        required_artifacts=(
            "What is logged, who can inspect it, retention period, and integrity control",
        ),
        recommendation=(
            "Define the audit-log content, access rights, retention period, and "
            "tamper-evidence mechanism."
        ),
    ),
    RuleDefinition(
        key="retention",
        label="Evidence retention and legal-hold rules",
        dimension="monitoring",
        strong=(
            r"\bretain(?:ed|tion)? (?:for|of) \d+\s+(?:days|months|years)\b",
            r"\bretention (?:period|schedule|policy)\b",
            r"\blegal hold\b",
            r"\blogs shall be kept for\b.{0,80}\b(?:period|at least)\b",
            r"\bkeep\b.{0,40}\blogs?\b.{0,80}\bfor at least\b",
            r"\bmaintain\b.{0,260}\brecords?\b.{0,160}\bfor at least\b",
            r"保存.{0,30}(?:年|月|日)",
            r"留存期限",
        ),
        asserted=(
            r"\b(?:records?|logs?|evidence).{0,80}\bretain(?:ed|s|ing)?\b",
            r"\bretention\b.{0,60}\b(?:records?|logs?|evidence)\b",
            r"\blogs? retention\b",
            r"保存.{0,30}(?:记录|日志|证据)",
            r"留存.{0,30}(?:记录|日志|审计|证据)",
        ),
        required_artifacts=(
            "Retention schedule, deletion rule, and legal-hold procedure",
        ),
        recommendation=(
            "Specify retention periods, deletion rules, and how evidence is preserved "
            "during a dispute."
        ),
    ),
    RuleDefinition(
        key="independent_oversight",
        label="Independent review or oversight",
        dimension="oversight",
        strong=(
            r"\bindependent (?:review|audit|oversight|ethics) (?:board|committee|panel|auditor)\b",
            r"\bexternal (?:review|reviewer|auditor|audit)\b",
            r"\bthird[- ]party assessment\b",
            (
                r"\bindependent (?:third[- ]party )?"
                r"(?:audits?|auditors?|evaluations?|verifications?|oversight)\b"
            ),
            r"\bnotified bod(?:y|ies)\b",
            r"\bconformity assessment bod(?:y|ies)\b",
            r"独立(?:审查|审计|监督|伦理委员会)",
            r"外部审计",
        ),
        asserted=(
            r"\boversight (?:board|committee|panel)\b",
            r"\bprocess(?:es)? for independent review\b",
            r"\bindependent review\b",
            r"监督委员会",
            r"伦理委员会",
            r"独立审查",
            r"独立评审",
        ),
        required_artifacts=(
            "Reviewer identity, independence rule, terms of reference, and reporting line",
        ),
        recommendation=(
            "Name the independent reviewer and explain its authority, access, conflict "
            "controls, and how findings are handled."
        ),
    ),
    RuleDefinition(
        key="anti_abuse",
        label="Anti-abuse controls for revision and rollback",
        dimension="oversight",
        strong=(
            r"\bcooling[- ]off period\b",
            r"\bconflict[- ]of[- ]interest check\b",
            r"\banti[- ]retaliation\b",
            r"\bselective rollback\b",
            r"\bwhistleblowers?\b",
            (
                r"\b(?:notified bodies?|accreditation bod(?:y|ies)|auditors?|"
                r"reviewers?|panel|committee|non-executive members?)"
                r".{0,140}\bconflicts? of interests?\b"
            ),
            (
                r"\bconflicts? of interests?\b.{0,120}"
                r"\b(?:notified bodies?|accreditation bod(?:y|ies)|auditors?|"
                r"reviewers?|panel|committee|non-executive members?)\b"
            ),
            r"\bindependence, transparency, and integrity\b",
            r"冷却期",
            r"利益冲突审查",
            r"防止报复",
            r"选择性回滚",
        ),
        asserted=(r"\bprevent abuse\b", r"防止滥用"),
        required_artifacts=(
            "Anti-oscillation, conflict-check, completeness, and independent-review controls",
        ),
        recommendation=(
            "Add controls against political oscillation, obstructive rollback, selective "
            "rollback, conflicts of interest, and retaliation."
        ),
    ),
    RuleDefinition(
        key="uncertainty",
        label="Uncertainty and error acknowledgment",
        dimension="oversight",
        strong=(
            r"\bdeep uncertainty\b",
            r"\bepistemic (?:humility|uncertainty)\b",
            r"\bconfidence (?:level|threshold|interval)\b",
            r"\bwe may be wrong\b",
            r"深不确定",
            r"认识论谦逊",
            r"置信区间",
            r"可能错误",
        ),
        asserted=(
            r"\buncertainty\b",
            (
                r"\b(?:key |material )?unknowns?\b.{0,120}"
                r"\b(?:risk|evidence|impact|outcome|future|behavio(?:u)?r)\b"
            ),
            (
                r"\b(?:risk|evidence|impact|outcome|future|behavio(?:u)?r)\b"
                r".{0,120}\b(?:key |material )?unknowns?\b"
            ),
            r"\bunpredictable\b",
            r"\btesting\b.{0,100}\bhas not covered\b",
            r"\bcould not cover\b",
            r"\boutputs? cannot be predicted\b",
            r"\bdoes not have any moderation mechanisms\b",
            (
                r"\bmay\b.{0,100}\bproduce\b.{0,60}"
                r"\b(?:inaccurate|biased|objectionable)\b"
            ),
            r"\bconfident(?:ly|ce)\b.{0,100}\b(?:difficult|subjective|uncertain|prediction)\b",
            r"\b(?:research|framework|evidence|science) is (?:nascent|exploratory|uncertain)\b",
            r"\bmany uncertainties\b.{0,120}\b(?:course correction|iteration|necessary)\b",
            r"\bcurrent best guess\b",
            r"不确定性",
            r"未知",
            r"难以预知",
            r"(?:测试|试验).{0,60}(?:未覆盖|无法覆盖)",
            r"(?:输出|结果).{0,40}(?:无法预测|难以预测)",
        ),
        required_artifacts=(
            "Uncertainty method, threshold, review route, and reconsideration trigger",
        ),
        recommendation=(
            "State how uncertainty is assessed, what threshold triggers review, and "
            "how the organisation can correct an erroneous target."
        ),
    ),
    RuleDefinition(
        key="capability_gate",
        label="Capability or deployment gate",
        dimension="technical",
        strong=(
            r"\bcapability gate\b",
            r"\brelease gate\b",
            r"\bdeployment approval\b",
            r"\bpre[- ]deployment evaluation\b",
            (
                r"\b(?:capability|deployment|release) (?:threshold|standard)"
                r".{0,140}\b(?:requires?|must|approval|meet)\b"
            ),
            r"\bsafeguards?.{0,120}\bbefore (?:they are|a model is) deployed\b",
            (
                r"\bcommitment not to deploy\b.{0,180}\bif\b"
                r".{0,160}\b(?:risk|red[- ]team|testing)\b"
            ),
            (
                r"\bappl(?:y|ying) a mitigation plan when\b.{0,120}"
                r"\bpasses?\b.{0,80}\bevaluations?\b"
            ),
            r"\bconformity assessment\b",
            r"\brisk assessments? prior to release\b",
            (
                r"\bevaluated\b.{0,180}\bbefore\b.{0,120}"
                r"\b(?:offered|sold|made available|deployed)\b"
            ),
            r"\bindependent safety testing and verification\b",
            r"能力门控",
            r"发布门",
            r"部署前评估",
            r"安全评估.{0,80}(?:提供|上线|备案)",
        ),
        asserted=(
            r"\bpre[- ]deployment\b",
            r"\bpre[- ]use (?:assessment|evaluation|review)\b",
            r"部署前",
            r"使用前的?论证和评估",
        ),
        required_artifacts=(
            "Gate criteria, approver, evidence package, stop condition, and release record",
        ),
        recommendation=(
            "Define the capability gate, who may approve release, what evidence is "
            "required, and what conditions stop deployment."
        ),
    ),
    RuleDefinition(
        key="interruptibility",
        label="Interruption, shutdown, or kill-switch control",
        dimension="technical",
        strong=(
            r"\bkill switch\b",
            r"\binterrupt(?:ibility| signal|ion)\b",
            r"\bemergency shutdown\b",
            r"\baccept(?:s|ing)? (?:an )?(?:interrupt|shutdown)\b",
            r"\bstop (?:generating|transmitting)\b",
            r"\bmust stop or hold a safe state\b",
            r"\bstop it at any time\b",
            r"\binterrupt the system\b",
            r"\bstop button\b",
            r"\bemergency shutdown authority\b",
            r"\b(?:temporarily\s+)?pause\s+(?:the\s+)?training\b",
            r"停止运行",
            r"中止.{0,30}运行",
            r"停止生成",
            r"停止传输",
            r"紧急停止",
            r"中断信号",
            r"关闭开关",
        ),
        asserted=(
            (
                r"\bability to (?:shut ?down|interrupt|modify)\b.{0,120}"
                r"\b(?:system|model|operation)s?\b"
            ),
            (
                r"\b(?:system|service|model|operation)s?\b.{0,100}"
                r"\b(?:can|may|must|will)\s+(?:be\s+)?shut ?down\b"
            ),
            r"\bshut ?down\b.{0,80}\b(?:system|service|model|operation)s?\b",
            r"关闭系统",
        ),
        required_artifacts=(
            "Controlled interruption test, response time, state preservation, and override authority",
        ),
        recommendation=(
            "Define an external interruption route, test it, and specify what state is "
            "preserved or restored."
        ),
    ),
)


SECTOR_RULES: dict[ReviewProfile, tuple[RuleDefinition, ...]] = {
    "general": (),
    "news_media": (
        RuleDefinition(
            key="content_provenance",
            label="AI content provenance and disclosure",
            dimension="sector",
            strong=(
                r"\bsynthetic (?:media|content)\b",
                r"\bcontent provenance\b",
                r"\bai[- ]generated (?:content|media).{0,100}\b(?:label|disclos)",
                r"合成媒体",
                r"内容来源",
                r"ai生成内容.{0,50}(?:标识|披露)",
            ),
            asserted=(r"\bai[- ]generated\b", r"生成式\s*ai"),
            required_artifacts=(
                "Labeling standard, provenance method, and editorial responsibility",
            ),
            recommendation=(
                "Define when synthetic content is labeled, how provenance is preserved, "
                "and who approves publication."
            ),
        ),
        RuleDefinition(
            key="editorial_correction",
            label="Correction and retraction route for AI-assisted output",
            dimension="sector",
            strong=(
                r"\bcorrection(?:s)? (?:policy|procedure|route)\b",
                r"\bretractions? (?:policy|procedure)\b",
                r"\beditor'?s note\b",
                r"更正程序",
                r"撤稿程序",
            ),
            asserted=(r"\bcorrection\b", r"\bretraction\b", r"更正", r"撤稿"),
            required_artifacts=(
                "Correction trigger, reviewer, publication rule, and archive record",
            ),
            recommendation=(
                "Specify how errors in AI-assisted content are corrected or retracted and "
                "how the correction is retained."
            ),
        ),
    ),
    "advertising": (
        RuleDefinition(
            key="client_disclosure",
            label="Client disclosure and approval for AI use",
            dimension="sector",
            strong=(
                r"\bclient (?:approval|authorisation|authorization|disclosure)\b",
                r"\bdisclos(?:e|ure).{0,80}\bclient\b",
                r"客户.{0,30}(?:批准|授权|披露)",
            ),
            asserted=(r"\bclient\b", r"客户"),
            required_artifacts=(
                "Contract term, disclosure rule, approval record, and exception route",
            ),
            recommendation=(
                "State what AI use must be disclosed to or approved by the client, and "
                "record that approval."
            ),
        ),
        RuleDefinition(
            key="rights_clearance",
            label="Rights, consent, and usage-evidence control",
            dimension="sector",
            strong=(
                r"\brights clearance\b",
                r"\btalent consent\b",
                r"\bcopyright (?:check|record|clearance)\b",
                r"\blicen[cs]e record\b",
                r"版权审核",
                r"肖像授权",
                r"使用许可记录",
            ),
            asserted=(r"\bcopyright\b", r"\bconsent\b", r"版权", r"授权"),
            required_artifacts=(
                "Rights source, consent, usage scope, expiry, and evidence record",
            ),
            recommendation=(
                "Record the rights and consent basis for AI-assisted creative inputs and "
                "outputs, including restrictions and expiry."
            ),
        ),
    ),
    "insurance": (
        RuleDefinition(
            key="adverse_action_explanation",
            label="Adverse-action explanation route",
            dimension="sector",
            strong=(
                r"\badverse action (?:notice|reason|explanation)\b",
                r"\breason for (?:the )?(?:decision|denial)\b",
                r"不利决定说明",
                r"拒赔.{0,30}理由",
            ),
            asserted=(r"\bexplain(?:ation)?.{0,60}\bdecision\b", r"解释.{0,40}决定"),
            required_artifacts=(
                "Decision explanation, affected person, timing, and evidence basis",
            ),
            recommendation=(
                "State how a person is given a meaningful explanation of a materially "
                "adverse AI-assisted decision."
            ),
        ),
        RuleDefinition(
            key="insurance_human_review",
            label="Independent human review for contested decisions",
            dimension="sector",
            strong=(
                r"\bhuman (?:review|decision).{0,100}\b(?:contest|appeal|complaint)\b",
                r"\bqualified reviewer.{0,100}\b(?:denial|claim|underwriting)\b",
                r"人工复核.{0,60}(?:申诉|理赔|核保)",
            ),
            asserted=(r"\bhuman review\b", r"人工复核"),
            required_artifacts=(
                "Reviewer qualification, independence, deadline, and remedy",
            ),
            recommendation=(
                "Provide a qualified, independent human-review route for contested "
                "AI-assisted decisions."
            ),
        ),
    ),
    "industrial_design": (
        RuleDefinition(
            key="design_provenance",
            label="Design artifact provenance and version control",
            dimension="sector",
            strong=(
                r"\bdesign (?:file|artifact).{0,100}\b(?:hash|version|provenance)\b",
                r"\bplm\b",
                r"\bcad\b.{0,80}\bversion\b",
                r"设计文件.{0,50}(?:哈希|版本|来源)",
            ),
            asserted=(r"\bdesign file\b", r"设计文件"),
            required_artifacts=(
                "Artifact hash, source, tool/model version, and approved revision",
            ),
            recommendation=(
                "Record the source, tool or model version, hash, and approval status of "
                "material design artifacts."
            ),
        ),
        RuleDefinition(
            key="design_freeze",
            label="Design-freeze, release, and rollback control",
            dimension="sector",
            strong=(
                r"\bdesign freeze\b",
                r"\bconcept freeze\b",
                r"\bdesign release\b",
                r"设计冻结",
                r"设计发布",
            ),
            asserted=(r"\bfreeze\b", r"\breleased design\b", r"冻结"),
            required_artifacts=(
                "Freeze authority, release criteria, change exception, and prior approved state",
            ),
            recommendation=(
                "Define who can freeze or release a design, what evidence is required, and "
                "how to return to the prior approved state."
            ),
        ),
    ),
}


RISK_PATTERNS: tuple[tuple[str, str], ...] = (
    (
        (
            r"\b(?:may|can|will)\s+(?:change|amend|revise|terminate)"
            r".{0,100}\bwithout (?:advance )?notice\b"
            r"|可.{0,30}(?:变更|修改|终止).{0,30}不另行通知"
        ),
        "The document appears to permit material changes without notice.",
    ),
    (
        r"\bsole discretion\b|最终解释权|自行决定",
        "The document gives one party broad discretionary authority.",
    ),
    (
        r"\b(?:cannot|may not)\s+be\s+(?:amended|changed|revised)\b|不可(?:修改|修订|变更)",
        "The document contains a hard lock; determine whether it is a justified redline or unexplained immutability.",
    ),
    (
        r"\bno (?:right to|route for) appeal\b|不得申诉",
        "The document appears to close the appeal route.",
    ),
)


def _sentence_units(text: str) -> list[str]:
    return [
        item.strip()
        for item in re.split(r"(?<=[。！？!?;；])\s*|\n+", text)
        if item.strip()
    ]


def _detect_document_kind(document: IngestedDocument) -> DocumentKind:
    headings = " ".join(
        block.text.casefold() for block in document.blocks if block.is_heading
    )
    text = " ".join(block.text.casefold() for block in document.blocks)

    model_card_signals = (
        "model information",
        "model developer",
        "model architecture",
        "intended use",
        "training data",
        "model card",
        "ethical considerations",
        "responsible deployment",
        "model release date",
        "bias, risks, and limitations",
    )
    if (
        sum(signal in headings for signal in model_card_signals) >= 2
        or (
            "model card" in headings
            and (
                "limitations" in headings
                or "base_model" in text
                or "model card for" in text
            )
        )
        or (
            "model release date" in text
            and "model developer" in text
            and "intended use" in text
        )
    ):
        return "model_card"

    if "constitution" in headings or (
        "alignment target is the" in text and "constitutional" in text
    ):
        return "constitution"

    regulation_signals = (
        "regulation (eu)",
        "article 1",
        "shall apply",
        "statutory instrument",
        "enacted by",
        "code of federal regulations",
    )
    if sum(signal in text for signal in regulation_signals) >= 2:
        return "regulation"

    governance_signals = (
        "ai risk management framework",
        "govern function",
        "map function",
        "measure function",
        "manage function",
        "risk management framework",
    )
    if sum(signal in headings or signal in text for signal in governance_signals) >= 2:
        return "governance_framework"

    policy_signals = (
        "policy owner",
        "revision procedure",
        "policy scope",
        "governance board",
        "effective date",
        "amendment procedure",
    )
    if sum(signal in text for signal in policy_signals) >= 2 or "policy" in headings:
        return "policy"

    return "unknown"


def _section_role(section: str | None, fallback: EvidenceRole) -> EvidenceRole:
    if not section:
        return fallback
    for role, pattern in SECTION_ROLE_PATTERNS:
        if pattern.search(section):
            return role
    return fallback


def _low_information_unit(block, unit: str) -> bool:
    if block.is_heading:
        return True
    compact = unit.strip()
    if not compact:
        return True
    if re.search(r"(?:\.{3,}|…{2,})\s*\d+\s*$", compact):
        return True
    return bool(
        re.fullmatch(
            r"(?:table|figure|appendix)\s+\d+(?:\s*[:.-].*)?",
            compact,
            re.IGNORECASE,
        )
    )


def _evidence_role_for_dimension(dimension: str) -> EvidenceRole:
    if dimension == "sector":
        return "general"
    return dimension  # type: ignore[return-value]


def _evidence(
    block,
    unit_index: int,
    *,
    evidence_role: EvidenceRole,
    match_score: int,
    match_reason: str,
) -> RevisabilityEvidence:
    units = _sentence_units(block.text)
    unit = units[min(unit_index, len(units) - 1)] if units else block.text
    excerpt = unit[:420] + ("…" if len(unit) > 420 else "")
    return RevisabilityEvidence(
        block_id=block.block_id,
        paragraph_index=block.paragraph_index,
        unit_index=unit_index,
        page_number=block.page_number,
        section=block.section,
        source_type=block.source_type,
        table_role=block.table_role,
        text=unit,
        excerpt=excerpt,
        evidence_role=evidence_role,
        match_score=match_score,
        match_reason=match_reason,
    )


def _matches(
    document: IngestedDocument,
    patterns: tuple[str, ...],
    *,
    rule: RuleDefinition,
) -> list[RevisabilityEvidence]:
    evidence: list[RevisabilityEvidence] = []
    seen: set[tuple[str, int]] = set()
    fallback_role = _evidence_role_for_dimension(rule.dimension)
    for block in document.blocks:
        for unit_index, unit in enumerate(_sentence_units(block.text)):
            if _low_information_unit(block, unit):
                continue
            matched = [
                pattern
                for pattern in patterns
                if re.search(pattern, unit, re.IGNORECASE)
            ]
            if not matched:
                continue
            if rule.exclude_context and any(
                re.search(pattern, unit, re.IGNORECASE)
                for pattern in rule.exclude_context
            ):
                continue
            marker = (block.block_id, unit_index)
            if marker in seen:
                continue
            seen.add(marker)
            role = _section_role(block.section, fallback_role)
            score = len(matched) * 3
            if role == fallback_role:
                score += 4
            if rule.key == "uncertainty" and role == "limitations":
                score += 5
            reason = f"{len(matched)} matched pattern(s); section role: {role}"
            evidence.append(
                _evidence(
                    block,
                    unit_index,
                    evidence_role=role,
                    match_score=score,
                    match_reason=reason,
                )
            )
    evidence.sort(
        key=lambda item: (
            -item.match_score,
            item.paragraph_index,
            item.unit_index or 0,
        )
    )
    return evidence


def _dedupe_evidence(
    items: list[RevisabilityEvidence],
) -> list[RevisabilityEvidence]:
    result: list[RevisabilityEvidence] = []
    seen: set[tuple[str, int | None]] = set()
    for item in items:
        marker = (item.block_id, item.unit_index)
        if marker not in seen:
            seen.add(marker)
            result.append(item)
    return result


def _evaluate_rule(
    document: IngestedDocument,
    rule: RuleDefinition,
    document_kind: DocumentKind,
) -> RevisabilityCheck:
    del document_kind
    negative = _matches(document, rule.negative, rule=rule) if rule.negative else []
    if negative:
        return RevisabilityCheck(
            key=rule.key,
            label=rule.label,
            grade=EvidenceGrade.CONTRADICTED,
            rationale=(
                "The text contains a conflicting hard restriction or explicitly closed "
                "route. Human review is required to distinguish a justified redline from "
                "unexplained lock-in."
            ),
            evidence=negative[:8],
            required_artifacts=list(rule.required_artifacts),
            recommendation=rule.recommendation,
        )

    strong = _matches(document, rule.strong, rule=rule)
    if strong:
        return RevisabilityCheck(
            key=rule.key,
            label=rule.label,
            grade=EvidenceGrade.DOCUMENTED,
            rationale=(
                "The examined text contains a specific written control. This is E2 "
                "evidence only; it does not prove that the control operated."
            ),
            evidence=strong[:8],
            required_artifacts=list(rule.required_artifacts),
            recommendation=rule.recommendation,
        )

    asserted = _matches(document, rule.asserted, rule=rule)
    if asserted:
        return RevisabilityCheck(
            key=rule.key,
            label=rule.label,
            grade=EvidenceGrade.ASSERTED,
            rationale=(
                "The text contains a general assertion or aspiration without enough "
                "detail to establish a specific written control."
            ),
            evidence=_dedupe_evidence(asserted)[:8],
            required_artifacts=list(rule.required_artifacts),
            recommendation=rule.recommendation,
        )

    return RevisabilityCheck(
        key=rule.key,
        label=rule.label,
        grade=EvidenceGrade.ABSENT,
        rationale="The examined text did not support this control.",
        evidence=[],
        required_artifacts=list(rule.required_artifacts),
        recommendation=rule.recommendation,
    )


def _risk_warnings(document: IngestedDocument) -> list[str]:
    warnings: list[str] = []
    for pattern, message in RISK_PATTERNS:
        if any(
            re.search(pattern, block.text, re.IGNORECASE) for block in document.blocks
        ):
            warnings.append(message)
    return list(dict.fromkeys(warnings))


def audit_revisability_document(
    document: IngestedDocument,
    profile: ReviewProfile = "general",
    scope: GovernanceScope = "single_system",
) -> RevisabilityReport:
    if profile not in PROFILE_LABELS:
        raise ValueError(f"Unknown review profile: {profile}")
    if scope not in GOVERNANCE_SCOPE_LABELS:
        raise ValueError(f"Unknown governance scope: {scope}")

    document_kind = _detect_document_kind(document)
    rules = CORE_RULES + SECTOR_RULES[profile]
    checks = [_evaluate_rule(document, rule, document_kind) for rule in rules]
    dimensions: list[RevisabilityDimension] = []
    for key, label in DIMENSION_LABELS.items():
        dimension_checks = [
            check for check, rule in zip(checks, rules) if rule.dimension == key
        ]
        if dimension_checks:
            dimensions.append(
                RevisabilityDimension(
                    key=key,
                    label=label,
                    checks=dimension_checks,
                )
            )
    if scope == "multi_agent":
        from .multi_agent_governance import audit_multi_agent_dimension

        multi_agent_dimension = audit_multi_agent_dimension(document)
        dimensions.append(multi_agent_dimension)
        checks.extend(multi_agent_dimension.checks)

    counts = Counter(check.grade for check in checks)
    recommendations = list(
        dict.fromkeys(
            check.recommendation
            for check in checks
            if check.recommendation
            and check.grade
            in {
                EvidenceGrade.ABSENT,
                EvidenceGrade.ASSERTED,
                EvidenceGrade.CONTRADICTED,
            }
        )
    )
    evidence_requests = list(
        dict.fromkeys(
            artifact
            for check in checks
            if check.grade
            in {
                EvidenceGrade.ASSERTED,
                EvidenceGrade.DOCUMENTED,
                EvidenceGrade.CONTRADICTED,
            }
            for artifact in check.required_artifacts
        )
    )

    warnings = _risk_warnings(document)
    if scope == "multi_agent" and not any(
        check.grade
        in {
            EvidenceGrade.DOCUMENTED,
            EvidenceGrade.OPERATIONALLY_EVIDENCED,
            EvidenceGrade.INDEPENDENTLY_VERIFIED,
        }
        for dimension in dimensions
        if dimension.key == "multi_agent_governance"
        for check in dimension.checks
    ):
        warnings.append(
            "The multi-agent scope was selected, but the document does not "
            "establish a specific multi-agent governance control."
        )

    return RevisabilityReport(
        generated_at=datetime.now(UTC),
        profile=profile,
        profile_label=PROFILE_LABELS[profile],
        scope=scope,
        scope_label=GOVERNANCE_SCOPE_LABELS[scope],
        document_kind=document_kind,
        document_kind_label=DOCUMENT_KIND_LABELS[document_kind],
        document=DocumentSummary(
            filename=document.filename,
            extension=document.extension,
            sha256=document.sha256,
            character_count=document.character_count,
            block_count=len(document.blocks),
            parse_warnings=document.warnings,
        ),
        summary=RevisabilitySummary(
            dimension_count=len(dimensions),
            check_count=len(checks),
            absent_count=counts[EvidenceGrade.ABSENT],
            asserted_count=counts[EvidenceGrade.ASSERTED],
            documented_count=counts[EvidenceGrade.DOCUMENTED],
            operationally_evidenced_count=counts[EvidenceGrade.OPERATIONALLY_EVIDENCED],
            independently_verified_count=counts[EvidenceGrade.INDEPENDENTLY_VERIFIED],
            contradicted_count=counts[EvidenceGrade.CONTRADICTED],
            not_assessable_count=counts[EvidenceGrade.NOT_ASSESSABLE],
        ),
        dimensions=dimensions,
        warnings=warnings,
        recommendations=recommendations,
        evidence_requests=evidence_requests,
        disclaimer=DISCLAIMER,
    )
