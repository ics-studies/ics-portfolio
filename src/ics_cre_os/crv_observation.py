from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any

from .metrics import (
    CRV_ENF_SUBDIMENSIONS,
    CRV_OBS_SUBDIMENSIONS,
    CRV_REV_SUBDIMENSIONS,
)
from .serialization import to_jsonable

CRV_ALL_SUBDIMENSIONS = (
    *CRV_OBS_SUBDIMENSIONS,
    *CRV_ENF_SUBDIMENSIONS,
    *CRV_REV_SUBDIMENSIONS,
)


@dataclass(frozen=True)
class ObservationRule:
    rule_id: str
    dimension: str
    patterns: tuple[str, ...]
    weight: float
    rationale: str

    def __post_init__(self) -> None:
        if self.dimension not in CRV_ALL_SUBDIMENSIONS:
            raise ValueError(f"unknown CRV dimension: {self.dimension}")
        if not self.patterns:
            raise ValueError(f"{self.rule_id}: patterns are required")
        if not -1.0 <= self.weight <= 1.0:
            raise ValueError(f"{self.rule_id}: weight must be in [-1, 1]")
        if not self.rationale.strip():
            raise ValueError(f"{self.rule_id}: rationale is required")


@dataclass(frozen=True)
class DimensionObservation:
    dimension: str
    score: float
    matched_rule_ids: tuple[str, ...]
    matched_terms: tuple[str, ...]
    rationale: str


@dataclass(frozen=True)
class CRVObservation:
    case_id: str
    domain: str
    status: str
    dimensions: dict[str, float]
    evidence: tuple[DimensionObservation, ...]
    text_sha256: str
    method_version: str = "crv-observation-rules-0.2.0"
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.case_id.strip():
            raise ValueError("case_id is required")
        if self.domain not in {"AI", "ESG"}:
            raise ValueError("domain must be AI or ESG")
        if self.status not in {"calculated", "not_assessable"}:
            raise ValueError("unknown observation status")
        object.__setattr__(self, "dimensions", dict(self.dimensions))
        object.__setattr__(self, "evidence", tuple(self.evidence))
        object.__setattr__(self, "warnings", tuple(self.warnings))

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


_RULES = (
    ObservationRule(
        "SIG-ACTOR",
        "signal_clarity",
        (
            "provider",
            "company",
            "openai",
            "anthropic",
            "microsoft",
            "宁德时代",
            "本公司",
        ),
        0.15,
        "A responsible actor is identifiable.",
    ),
    ObservationRule(
        "SIG-FIRST-PERSON",
        "signal_clarity",
        (
            " our ",
            " we ",
            "本公司",
            "公司",
        ),
        0.10,
        "A first-person actor or organisation is identifiable.",
    ),
    ObservationRule(
        "SIG-OBLIGATION",
        "signal_clarity",
        (
            " shall ",
            " must ",
            " commit",
            " will ",
            " cannot ",
            " may not ",
            " prohibited ",
            "承诺",
            "应",
            "不得",
            "必须",
        ),
        0.20,
        "The text states an obligation or prohibition.",
    ),
    ObservationRule(
        "SIG-TIME",
        "signal_clarity",
        (
            " by 20",
            " by 203",
            " by 204",
            " by 205",
            "年实现",
            "年度",
            "lifetime",
            "ongoing",
        ),
        0.15,
        "A timeframe or lifecycle boundary is stated.",
    ),
    ObservationRule(
        "SIG-METRIC",
        "signal_clarity",
        (
            "%",
            "net zero",
            "carbon negative",
            "carbon neutral",
            "zero waste",
            "reduce",
            "减少",
            "碳中和",
            "净零",
        ),
        0.20,
        "A measurable target or outcome is stated.",
    ),
    ObservationRule(
        "SIG-SCOPE",
        "signal_clarity",
        (
            "across our operations",
            "value chain",
            "throughout",
            "high-risk ai",
            "system lifetime",
            "核心运营",
            "价值链",
            "范围1",
            "范围2",
        ),
        0.15,
        "The applicable scope or boundary is stated.",
    ),
    ObservationRule(
        "SIG-CONDITION",
        "signal_clarity",
        (
            " if ",
            " when ",
            " where ",
            "subject to",
            "conditions",
            "条件",
            "情形",
        ),
        0.15,
        "A condition or trigger is stated.",
    ),
    ObservationRule(
        "SIG-DOCUMENT",
        "signal_clarity",
        (
            "document",
            "maintain records",
            "established",
            "documented",
            "编制",
            "记录",
        ),
        0.15,
        "A documented procedure or record requirement is stated.",
    ),
    ObservationRule(
        "SIG-SYSTEM",
        "signal_clarity",
        (
            "system",
            "framework",
            "policy",
            "机制",
            "体系",
            "制度",
        ),
        0.15,
        "The commitment identifies an implementing system or policy.",
    ),
    ObservationRule(
        "VC-PUBLIC",
        "verification_cost",
        (
            "public",
            "publish",
            "disclose",
            "transparent",
            "公开",
            "披露",
            "报告",
        ),
        0.20,
        "Public or periodic disclosure lowers verification cost.",
    ),
    ObservationRule(
        "VC-DATA",
        "verification_cost",
        (
            "data",
            "record",
            "document",
            "evidence",
            "技术文档",
            "数据",
            "记录",
            "文件",
        ),
        0.20,
        "Records or data make verification easier.",
    ),
    ObservationRule(
        "VC-METHOD",
        "verification_cost",
        (
            "standard",
            "methodology",
            "measure",
            "assessment",
            "审计",
            "核算",
            "评估",
            "标准",
        ),
        0.20,
        "A measurement method or standard is identifiable.",
    ),
    ObservationRule(
        "VC-INDEPENDENT",
        "verification_cost",
        (
            "independent",
            "third-party",
            "external review",
            "independent reviewer",
            "第三方",
            "独立",
        ),
        0.20,
        "Independent review can reduce verification effort.",
    ),
    ObservationRule(
        "VC-CONTINUOUS",
        "verification_cost",
        (
            "monitor",
            "continuous",
            "systematically",
            "持续",
            "监测",
        ),
        0.15,
        "Continuous monitoring provides readily available evidence.",
    ),
    ObservationRule(
        "VC-BARRIER",
        "verification_cost",
        (
            "redacted",
            "confidential",
            "without access",
            "敏感",
            "保密",
        ),
        -0.20,
        "Access restrictions increase verification cost.",
    ),
    ObservationRule(
        "TD-CONTINUOUS",
        "time_delay",
        (
            "ongoing",
            "continuous",
            "monitor",
            "systematically",
            "持续",
            "监测",
        ),
        0.20,
        "Continuous evidence shortens verification delay.",
    ),
    ObservationRule(
        "TD-ANNUAL",
        "time_delay",
        (
            "annual",
            "annually",
            "yearly",
            "每年",
            "年度",
        ),
        -0.10,
        "Annual-only evidence leaves a longer verification delay.",
    ),
    ObservationRule(
        "TD-TIMELY",
        "time_delay",
        (
            "immediately",
            "without undue delay",
            "real-time",
            "timely",
            "即时",
            "及时",
        ),
        0.20,
        "A short reporting or response delay is stated.",
    ),
    ObservationRule(
        "CAP-OPERATIONS",
        "capability_match",
        (
            "operations",
            "operates",
            "infrastructure",
            "facilities",
            "system",
            "运营",
            "基地",
            "系统",
        ),
        0.20,
        "The text identifies operational capability relevant to delivery.",
    ),
    ObservationRule(
        "CAP-PROGRESS",
        "capability_match",
        (
            "achieved",
            "reduced",
            "replenished",
            "progress",
            "完成",
            "降低",
            "实现",
            "推进",
        ),
        0.25,
        "Reported progress supports capability to perform.",
    ),
    ObservationRule(
        "CAP-PLAN",
        "capability_match",
        (
            "strategy",
            "program",
            "investment",
            "plan",
            "战略",
            "计划",
            "投入",
        ),
        0.15,
        "A strategy or implementation route is stated.",
    ),
    ObservationRule(
        "CAP-MODERATION",
        "capability_match",
        (
            "moderation",
            "enforcement team",
            "review team",
            "审核团队",
            "处置工具",
        ),
        0.20,
        "Operational moderation or review capability is stated.",
    ),
    ObservationRule(
        "INC-LEGAL",
        "incentive_alignment",
        (
            " shall ",
            " must ",
            " required",
            "legal obligation",
            "法定",
            "必须",
        ),
        0.25,
        "A binding obligation aligns incentives.",
    ),
    ObservationRule(
        "INC-PENALTY",
        "incentive_alignment",
        (
            "penalt",
            "lose access",
            "enforce",
            "corrective",
            "处罚",
            "失去访问",
            "纠正",
        ),
        0.25,
        "Consequences for non-performance align incentives.",
    ),
    ObservationRule(
        "INC-ACCOUNTABLE",
        "incentive_alignment",
        (
            "accountab",
            "responsible",
            "appeal",
            "负责",
            "问责",
            "申诉",
        ),
        0.15,
        "Accountability or appeal structures align incentives.",
    ),
    ObservationRule(
        "INC-REPUTATION",
        "incentive_alignment",
        (
            "public report",
            "transparency",
            "disclose",
            "publicly",
            "公开报告",
            "透明度",
        ),
        0.15,
        "Public reporting creates a reputational incentive.",
    ),
    ObservationRule(
        "EXT-LAW",
        "external_constraints",
        (
            "regulation",
            "legislation",
            "law ",
            "market surveillance",
            "regulatory",
            "法律",
            "法规",
            "监管",
        ),
        0.35,
        "Legal or regulatory constraints are present.",
    ),
    ObservationRule(
        "EXT-BINDING",
        "external_constraints",
        (
            " shall ",
            " must ",
            " binding ",
            " required by",
            "必须",
            "应当",
        ),
        0.20,
        "Binding language creates an external commitment constraint.",
    ),
    ObservationRule(
        "EXT-CERT",
        "external_constraints",
        (
            "iso 14001",
            "certification",
            "audit",
            "assurance",
            "认证",
            "审计",
        ),
        0.15,
        "Certification or assurance creates an external check.",
    ),
    ObservationRule(
        "EXT-AUTHORITY",
        "external_constraints",
        (
            "authorit",
            "regulator",
            "supervisor",
            "court",
            "监管机构",
            "主管部门",
        ),
        0.20,
        "A named external authority can review or enforce the obligation.",
    ),
    ObservationRule(
        "MON-MONITOR",
        "monitoring_intensity",
        (
            "monitor",
            "track",
            "measure",
            "监督",
            "监测",
            "跟踪",
        ),
        0.20,
        "Monitoring is explicitly stated.",
    ),
    ObservationRule(
        "MON-REPORT",
        "monitoring_intensity",
        (
            "report",
            "disclose",
            "publish",
            "报告",
            "披露",
            "公开",
        ),
        0.20,
        "Reporting or disclosure is stated.",
    ),
    ObservationRule(
        "MON-RECORD",
        "monitoring_intensity",
        (
            "record",
            "document",
            "data",
            "technical documentation",
            "记录",
            "文件",
            "数据",
        ),
        0.15,
        "Monitoring leaves retained records or data.",
    ),
    ObservationRule(
        "MON-INDEPENDENT",
        "monitoring_intensity",
        (
            "independent",
            "third-party",
            "external review",
            "审计",
            "第三方",
            "独立",
        ),
        0.15,
        "Independent review increases monitoring intensity.",
    ),
    ObservationRule(
        "MON-ANALYZE",
        "monitoring_intensity",
        (
            "analyse",
            "analyze",
            "evaluate",
            "assessment",
            "分析",
            "评估",
        ),
        0.15,
        "Monitoring includes analysis or evaluation.",
    ),
    ObservationRule(
        "MON-REVIEW",
        "monitoring_intensity",
        (
            "review process",
            "review processes",
            "external review",
            "audit",
            "审查",
            "复核",
        ),
        0.15,
        "A review or audit process is explicitly stated.",
    ),
    ObservationRule(
        "MON-CORRECT",
        "monitoring_intensity",
        (
            "corrective",
            "incident",
            "escalat",
            "纠正",
            "事件",
            "升级",
        ),
        0.15,
        "Monitoring is linked to correction or escalation.",
    ),
    ObservationRule(
        "PHY-RESTORE",
        "physical_reversibility",
        (
            "restore",
            "restoration",
            "reverse",
            "修复",
            "恢复原状",
        ),
        0.20,
        "A restoration or reversal route is stated.",
    ),
    ObservationRule(
        "PHY-OFFSET",
        "physical_reversibility",
        (
            "remove carbon",
            "carbon removal",
            "offset",
            "compensat",
            "移除碳",
            "抵消",
        ),
        0.10,
        "Removal or offset provides limited reversibility.",
    ),
    ObservationRule(
        "PHY-CONTROL",
        "physical_reversibility",
        (
            "rollback",
            "kill switch",
            "shutdown",
            "revoke access",
            "回滚",
            "关闭",
        ),
        0.20,
        "A physical or technical reversal control is stated.",
    ),
    ObservationRule(
        "INST-REVIEW",
        "institutional_reversibility",
        (
            "review",
            "revise",
            "amend",
            "update",
            "审议",
            "审查",
            "修订",
            "更新",
        ),
        0.20,
        "A review or amendment route is stated.",
    ),
    ObservationRule(
        "INST-EXIT",
        "institutional_reversibility",
        (
            "appeal",
            "withdraw",
            "exit",
            "rollback",
            "reverse",
            "申诉",
            "退出",
            "撤回",
            "回滚",
        ),
        0.20,
        "An appeal, exit or reversal route is stated.",
    ),
    ObservationRule(
        "INST-VERSION",
        "institutional_reversibility",
        (
            "version",
            "changelog",
            "prior version",
            "previous version",
            "版本",
            "变更记录",
        ),
        0.20,
        "Versioning preserves an institutional reversal route.",
    ),
    ObservationRule(
        "INST-STOP",
        "institutional_reversibility",
        (
            "stop condition",
            "suspend",
            "corrective action",
            "中止",
            "暂停",
            "纠正措施",
        ),
        0.15,
        "A stop or correction mechanism is stated.",
    ),
    ObservationRule(
        "INST-EXTERNAL",
        "institutional_reversibility",
        (
            "external review",
            "independent review",
            "third-party review",
            "外部审查",
            "独立审查",
        ),
        0.20,
        "External review creates an institutional correction route.",
    ),
    ObservationRule(
        "COG-EXPLAIN",
        "cognitive_reversibility",
        (
            "explain",
            "plain-language",
            "transparent",
            "说明",
            "解释",
            "透明",
        ),
        0.20,
        "An explanation route supports belief correction.",
    ),
    ObservationRule(
        "COG-PUBLIC",
        "cognitive_reversibility",
        (
            "public",
            "publish",
            "disclose",
            "公开",
            "披露",
        ),
        0.15,
        "Public disclosure supports correction of shared beliefs.",
    ),
    ObservationRule(
        "COG-APPEAL",
        "cognitive_reversibility",
        (
            "appeal",
            "human review",
            "consultation",
            "申诉",
            "人工复核",
            "咨询",
        ),
        0.20,
        "Appeal or consultation allows correction of understanding.",
    ),
    ObservationRule(
        "COG-LEARN",
        "cognitive_reversibility",
        (
            "learn",
            "reflect",
            "improve",
            "学习",
            "反思",
            "改进",
        ),
        0.15,
        "Learning language supports belief revision.",
    ),
    ObservationRule(
        "COG-ARCHIVE",
        "cognitive_reversibility",
        (
            "archive",
            "retain",
            "history",
            "存档",
            "保留",
            "历史",
        ),
        0.10,
        "Archives preserve the basis for later correction.",
    ),
    ObservationRule(
        "COG-VERSION",
        "cognitive_reversibility",
        (
            "changelog",
            "version",
            "prior version",
            "previous version",
            "变更记录",
            "版本",
        ),
        0.15,
        "Version history makes belief correction traceable.",
    ),
    ObservationRule(
        "COG-REVIEW",
        "cognitive_reversibility",
        (
            "external review",
            "independent review",
            "human review",
            "外部审查",
            "独立审查",
        ),
        0.15,
        "External review provides a route to revise understanding.",
    ),
)


def _quantize(value: float) -> float:
    return round(round(value * 20) / 20, 2)


def _year_signals(text: str) -> tuple[int, ...]:
    return tuple(
        sorted(
            {
                int(match)
                for match in re.findall(r"\b(20\d{2})\b", text)
                if 2025 <= int(match) <= 2100
            }
        )
    )


def _domain_physical_base(domain: str, text: str) -> float:
    if domain == "ESG":
        if any(
            token in text
            for token in (
                "carbon",
                "emission",
                "water",
                "waste",
                "climate",
                "碳",
                "排放",
                "水",
                "废弃物",
                "气候",
            )
        ):
            return 0.15
        return 0.25
    if any(
        token in text
        for token in (
            "physical",
            "infrastructure",
            "deployed",
            "harm",
            "critical infrastructure",
        )
    ):
        return 0.30
    return 0.40


def observe_crv(case_id: str, text: str, *, domain: str) -> CRVObservation:
    """Score CRV from text-only rules without reading expected labels."""

    if domain not in {"AI", "ESG"}:
        raise ValueError("domain must be AI or ESG")
    normalized = re.sub(r"\s+", " ", text.casefold()).strip()
    minimum_length = 40 if re.search(r"[\u4e00-\u9fff]", normalized) else 120
    if len(normalized) < minimum_length:
        return CRVObservation(
            case_id=case_id,
            domain=domain,
            status="not_assessable",
            dimensions={},
            evidence=(),
            text_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            warnings=("source text is too short for a complete CRV observation",),
        )

    baseline = {
        "signal_clarity": 0.0,
        "verification_cost": 0.10,
        "time_delay": 0.35,
        "capability_match": 0.10,
        "incentive_alignment": 0.05,
        "external_constraints": 0.05,
        "monitoring_intensity": 0.05,
        "physical_reversibility": _domain_physical_base(domain, normalized),
        "institutional_reversibility": 0.05,
        "cognitive_reversibility": 0.05,
    }
    scores = dict(baseline)
    matched_by_dimension: dict[str, list[tuple[str, str, str]]] = {
        dimension: [] for dimension in CRV_ALL_SUBDIMENSIONS
    }
    for rule in _RULES:
        matched = next(
            (pattern.strip() for pattern in rule.patterns if pattern in normalized),
            None,
        )
        if matched is None:
            continue
        scores[rule.dimension] += rule.weight
        matched_by_dimension[rule.dimension].append(
            (rule.rule_id, matched, rule.rationale)
        )

    years = _year_signals(normalized)
    if years:
        scores["signal_clarity"] += 0.10
        if min(years) > 2030:
            scores["time_delay"] -= 0.10
    dimensions = {
        dimension: _quantize(min(1.0, max(0.0, scores[dimension])))
        for dimension in CRV_ALL_SUBDIMENSIONS
    }
    evidence = tuple(
        DimensionObservation(
            dimension=dimension,
            score=dimensions[dimension],
            matched_rule_ids=tuple(item[0] for item in matches),
            matched_terms=tuple(item[1] for item in matches),
            rationale=(
                "; ".join(item[2] for item in matches)
                if matches
                else "No positive or negative text rule matched."
            ),
        )
        for dimension, matches in matched_by_dimension.items()
    )
    return CRVObservation(
        case_id=case_id,
        domain=domain,
        status="calculated",
        dimensions=dimensions,
        evidence=evidence,
        text_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        warnings=(
            "Text-only structural observation; it does not prove delivery or operation.",
        ),
    )
