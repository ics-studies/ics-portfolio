from __future__ import annotations

from ics_cre_os.crv_observation import CRV_ALL_SUBDIMENSIONS, observe_crv


def test_legal_monitoring_text_is_observable_and_enforceable() -> None:
    text = (
        "Providers shall establish and document a post-market monitoring system. "
        "The provider must systematically collect data, maintain technical "
        "documentation and publish annual reports. An independent external "
        "reviewer evaluates the records, and market surveillance authorities may "
        "impose corrective action."
    )
    result = observe_crv("legal", text, domain="AI")
    assert result.status == "calculated"
    assert set(result.dimensions) == set(CRV_ALL_SUBDIMENSIONS)
    assert result.dimensions["signal_clarity"] >= 0.65
    assert result.dimensions["external_constraints"] >= 0.75
    assert result.dimensions["monitoring_intensity"] >= 0.75
    assert any(item.matched_rule_ids for item in result.evidence)


def test_voluntary_vague_text_scores_lower_than_binding_text() -> None:
    vague = observe_crv(
        "vague",
        "We care about responsible innovation and will continue to work with "
        "partners. We hope to improve our approach over time and remain "
        "committed to listening to people.",
        domain="AI",
    )
    binding = observe_crv(
        "binding",
        "The provider must monitor the system continuously, retain records, "
        "publish annual reports and report incidents without undue delay. "
        "The regulator may impose penalties for non-compliance.",
        domain="AI",
    )
    assert (
        binding.dimensions["external_constraints"]
        > vague.dimensions["external_constraints"]
    )
    assert (
        binding.dimensions["monitoring_intensity"]
        > vague.dimensions["monitoring_intensity"]
    )


def test_chinese_esg_text_is_detected_deterministically() -> None:
    text = (
        "宁德时代承诺，到2030年将核心运营碳排放减少50%，"
        "每年披露第三方审计报告，并建立纠正措施和回滚方案。"
    )
    first = observe_crv("cn", text, domain="ESG")
    second = observe_crv("cn", text, domain="ESG")
    assert first == second
    assert first.dimensions["signal_clarity"] >= 0.5
    assert first.dimensions["monitoring_intensity"] >= 0.35
    assert first.dimensions["physical_reversibility"] <= 0.35


def test_short_text_is_not_assessable() -> None:
    result = observe_crv("short", "We will improve.", domain="AI")
    assert result.status == "not_assessable"
    assert result.dimensions == {}
    assert "too short" in result.warnings[0]


def test_restoring_access_is_not_treated_as_physical_reversal() -> None:
    text = (
        "OpenAI must review an appeal after a policy violation. The company "
        "may restore access after the user resolves the issue, retain a "
        "version history and publish a policy update. Public reporting must "
        "explain the decision and preserve prior versions."
    )
    result = observe_crv("access", text, domain="AI")
    assert result.dimensions["physical_reversibility"] <= 0.4
    assert result.dimensions["institutional_reversibility"] >= 0.5
    assert result.method_version == "crv-observation-rules-0.3.0"


def test_statutory_enforcement_chain_is_detected() -> None:
    text = (
        "This Act imposes duties of care on providers of regulated services. "
        "OFCOM may issue a penalty notice, bring civil proceedings for an "
        "injunction and take enforcement action. Providers must comply with "
        "the regulatory framework and retain records."
    )
    result = observe_crv("statute", text, domain="AI")
    assert result.dimensions["external_constraints"] >= 0.9
    assert result.dimensions["incentive_alignment"] >= 0.6


def test_chinese_complaint_and_enforcement_terms_are_detected() -> None:
    text = (
        "主管部门发现违法内容后，应当责令限期改正，情节严重的，"
        "责令暂停提供相关服务，并依法给予行政处罚。"
        "服务提供者应当建立投诉、举报机制，公布处理流程和反馈时限，"
        "及时受理并反馈处理结果。"
    )
    result = observe_crv("cn-enforcement", text, domain="AI")
    assert result.dimensions["external_constraints"] >= 0.6
    assert result.dimensions["institutional_reversibility"] >= 0.35
    assert result.dimensions["cognitive_reversibility"] >= 0.45
