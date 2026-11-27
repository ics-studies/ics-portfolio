from __future__ import annotations

import hashlib

from esg_commitment_audit.api import audit_text
from esg_commitment_audit.audit import audit_document
from esg_commitment_audit.extractor import extract_commitments
from esg_commitment_audit.ingest import ingest_bytes
from esg_commitment_audit.models import DocumentBlock, IngestedDocument


def test_extracts_structured_climate_commitment() -> None:
    text = (
        "公司承诺以2020年为基准年，到2030年将范围1和范围2碳排放减少50%，"
        "由可持续发展委员会负责并每年披露进展。"
    )
    report = audit_text(text)
    assert len(report.commitments) == 1
    item = report.commitments[0]
    assert item.category == "E"
    assert item.facts.baseline_year == 2020
    assert item.facts.target_year == 2030
    assert 50.0 in item.facts.target_percentages
    assert item.facts.scopes_covered
    assert item.facts.responsible_bodies


def test_does_not_treat_factual_description_as_commitment() -> None:
    document = ingest_bytes(
        b"The report describes historical carbon emissions in 2023.",
        "history.txt",
    )
    assert extract_commitments(document) == []


def test_does_not_treat_explicit_negation_as_commitment() -> None:
    document = ingest_bytes(
        b"The company does not commit to a carbon target.",
        "negative.txt",
    )
    assert extract_commitments(document) == []


def test_weak_language_is_preserved() -> None:
    document = ingest_bytes(
        "我们努力在未来条件允许时适当减少碳排放。".encode(),
        "weak.txt",
    )
    records = extract_commitments(document)
    assert len(records) == 1
    assert records[0].strength == "weak"


def test_duplicate_sentences_are_merged() -> None:
    text = "公司承诺到2030年减少碳排放50%。\n\n公司承诺到2030年减少碳排放50%。"
    report = audit_text(text)
    assert report.summary.commitment_count == 1


def test_progress_and_target_scope_notes_are_not_commitments() -> None:
    text = (
        "In line with our target, projects already divert 75% of construction "
        "waste.\n\nStrengthened our replenishment target to focus on total "
        "water withdrawals."
    )
    report = audit_text(text)
    assert report.summary.commitment_count == 0


def test_external_country_target_is_not_company_commitment() -> None:
    report = audit_text("中国2030年碳达峰目标\n\n中国2060年碳中和目标")
    assert report.summary.commitment_count == 0


def test_table_target_and_progress_labels_are_atomized() -> None:
    report = audit_text(
        "减量目标：2025年单位产量碳排放较2021年减少10%。目标进展：推进中。"
    )
    assert report.summary.commitment_count == 1
    assert "减量目标" in report.commitments[0].text
    assert "推进中" not in report.commitments[0].text


def test_candidate_key_is_stable_for_same_evidence() -> None:
    text = "公司承诺到2030年减少碳排放50%。"
    first = audit_text(text).commitments[0].candidate_key
    second = audit_text(text).commitments[0].candidate_key
    assert first == second
    assert first.startswith(hashlib.sha256(text.encode()).hexdigest()[:10] + "-p000-")


def test_progress_framing_and_third_party_goal_are_rejected() -> None:
    text = (
        "We’re approaching our goal to remove plastics by 2030. "
        "By joining in our goal to remove plastics by 2030, some vendors "
        "are taking action."
    )
    report = audit_text(text)
    assert report.summary.commitment_count == 0


def test_future_aim_with_quantity_is_accepted() -> None:
    report = audit_text(
        "By 2030, we aim for 25% of our devices’ product content to come "
        "from recycled materials."
    )
    assert report.summary.commitment_count == 1
    assert report.commitments[0].category == "E"


def test_spelled_out_percent_is_parsed_as_quantity() -> None:
    report = audit_text(
        "We are committed to reducing emissions by 75 percent by 2030 "
        "from a 2015 baseline."
    )
    assert report.summary.commitment_count == 1
    assert report.commitments[0].facts.target_percentages == [75.0]


def test_table_year_outcome_is_target_but_milestone_label_is_not() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text="中期（至2032年的科学碳目标）",
            paragraph_index=1,
            table_role="target",
            source_type="table",
        ),
        DocumentBlock(
            block_id="b00002",
            text="不晚于2050年实现碳中和",
            paragraph_index=2,
            table_role="target",
            source_type="table",
        ),
    ]
    document = IngestedDocument(
        filename="table.pdf",
        extension=".pdf",
        sha256="abc",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    commitments = extract_commitments(document)
    assert len(commitments) == 1
    assert "2050" in commitments[0].text


def test_concrete_recurring_obligation_is_accepted() -> None:
    report = audit_text("公司每年至少举办一次供应商负责任矿产管理培训。")
    assert report.summary.commitment_count == 1
    assert report.commitments[0].category == "S"


def test_reworded_quantified_targets_are_deduplicated() -> None:
    text = (
        "By 2030, we aim for 25% of our devices’ content to come from "
        "recycled materials. "
        "25% of our devices’ content is expected to come from recycled "
        "materials by 2030."
    )
    report = audit_text(text)
    assert report.summary.commitment_count == 1


def test_same_percentage_without_target_years_is_not_deduplicated() -> None:
    blocks = [
        DocumentBlock(
            block_id=f"b{index:05d}",
            text=text,
            paragraph_index=index,
            table_role="target",
            source_type="table",
        )
        for index, text in enumerate(
            ("供应商行为准则签署率100%", "董事会独立董事比例不低于100%"),
            start=1,
        )
    ]
    document = IngestedDocument(
        filename="table.pdf",
        extension=".pdf",
        sha256="same-percent",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    assert len(extract_commitments(document)) == 2


def test_progress_sentence_with_explicit_target_keeps_target_value() -> None:
    report = audit_text(
        "Reduced global datacenter WUE by 25% from our 2022 baseline, "
        "progressing toward our 40% reduction target by 2030."
    )
    assert report.summary.commitment_count == 1
    commitment = report.commitments[0]
    assert commitment.facts.baseline_year == 2022
    assert commitment.facts.target_year == 2030
    assert commitment.facts.target_percentages == [40.0]


def test_supplier_saf_target_is_extracted() -> None:
    report = audit_text(
        "We updated our Supplier Code of Conduct to request that suppliers "
        "purchase SAF for Microsoft-related travel where possible by 2030."
    )
    assert report.summary.commitment_count == 1
    commitment = report.commitments[0]
    assert commitment.category == "E"
    assert commitment.facts.target_year == 2030


def test_target_definition_or_achievement_footnote_is_not_a_commitment() -> None:
    report = audit_text(
        "This category represents more than 90% of the renewable energy "
        "applied to achieve our 2025 target."
    )
    assert report.summary.commitment_count == 0


def test_authoritative_target_cell_without_target_word_is_accepted() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text="Operate on carbon-free energy 24/7 by 2030.",
            paragraph_index=1,
            page_number=10,
            source_type="table",
            table_role="target",
        )
    ]
    document = IngestedDocument(
        filename="target-table.pdf",
        extension=".pdf",
        sha256="target-table",
        character_count=len(blocks[0].text),
        blocks=blocks,
    )
    commitments = extract_commitments(document)
    assert len(commitments) == 1
    assert commitments[0].facts.target_year == 2030


def test_energy_management_target_cells_are_accepted() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text=(
                "Maintain or improve average annual fleet-wide PUE across "
                "Google data centers year over year."
            ),
            paragraph_index=1,
            page_number=9,
            source_type="table",
            table_role="target",
        ),
        DocumentBlock(
            block_id="b00002",
            text=(
                "Maintain ISO 50001 energy management system certification "
                "for Google-owned data centers."
            ),
            paragraph_index=2,
            page_number=9,
            source_type="table",
            table_role="target",
        ),
    ]
    document = IngestedDocument(
        filename="energy-management.pdf",
        extension=".pdf",
        sha256="energy-management",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    assert len(extract_commitments(document)) == 2


def test_water_replenishment_percentage_above_100_is_preserved() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text=(
                "Replenish 120% of the water we consume across our offices "
                "and data centers."
            ),
            paragraph_index=1,
            page_number=9,
            source_type="table",
            table_role="target",
        )
    ]
    document = IngestedDocument(
        filename="water-target.pdf",
        extension=".pdf",
        sha256="water-target",
        character_count=len(blocks[0].text),
        blocks=blocks,
    )
    commitments = extract_commitments(document)
    assert len(commitments) == 1
    assert commitments[0].facts.target_percentages == [120.0]


def test_zero_waste_goals_with_different_scopes_remain_distinct() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text=(
                "Achieve Zero Waste to Landfill for our global data center operations."
            ),
            paragraph_index=1,
            page_number=9,
            source_type="table",
            table_role="target",
        ),
        DocumentBlock(
            block_id="b00002",
            text=(
                "Achieve UL 2799 Zero Waste to Landfill certification at all "
                "final assembly manufacturing sites by 2022."
            ),
            paragraph_index=2,
            page_number=11,
            source_type="table",
            table_role="target",
        ),
    ]
    document = IngestedDocument(
        filename="zero-waste-scopes.pdf",
        extension=".pdf",
        sha256="zero-waste-scopes",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    assert len(extract_commitments(document)) == 2


def test_historical_range_statistic_is_not_a_commitment() -> None:
    report = audit_text(
        "From 2010 to 2021, we signed more than 60 agreements totaling more "
        "than 7 GW of renewable energy."
    )
    assert report.summary.commitment_count == 0


def test_cumulative_footnote_is_not_a_commitment() -> None:
    report = audit_text(
        "Based on our cumulative renewable electricity purchased in "
        "megawatt-hours (MWh) from 2012 to 2021."
    )
    assert report.summary.commitment_count == 0


def test_target_year_is_inferred_from_the_same_commitment_block() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text=(
                "Our commitment to become water positive by 2030 includes "
                "reducing water use. Reduced global datacenter water usage "
                "effectiveness by 25% from the 2022 baseline, progressing "
                "toward our 40% reduction target."
            ),
            paragraph_index=1,
            page_number=62,
        )
    ]
    document = IngestedDocument(
        filename="same-block.pdf",
        extension=".pdf",
        sha256="same-block",
        character_count=len(blocks[0].text),
        blocks=blocks,
    )
    commitments = extract_commitments(document)
    water_goal = next(
        item for item in commitments if item.facts.target_percentages == [40.0]
    )
    assert water_goal.facts.baseline_year == 2022
    assert water_goal.facts.target_year == 2030


def test_chart_target_year_ignores_report_publication_year() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text=(
                "Reducing campus waste supports our 90% operational waste "
                "diversion target."
            ),
            paragraph_index=1,
            page_number=37,
        ),
        DocumentBlock(
            block_id="b00002",
            text="2026",
            paragraph_index=2,
            page_number=37,
        ),
        DocumentBlock(
            block_id="b00003",
            text="2030",
            paragraph_index=3,
            page_number=37,
        ),
        DocumentBlock(
            block_id="b00004",
            text="TARGET",
            paragraph_index=4,
            page_number=37,
        ),
    ]
    document = IngestedDocument(
        filename="chart.pdf",
        extension=".pdf",
        sha256="chart-year",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    commitment = extract_commitments(document)[0]
    assert commitment.facts.target_year == 2030


def test_progress_header_year_is_not_inferred_as_target_year() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text="Achieve zero waste to landfill for our data center operations.",
            paragraph_index=1,
            page_number=9,
            source_type="table",
            table_role="target",
        ),
        DocumentBlock(
            block_id="b00002",
            text="2021 progress",
            paragraph_index=2,
            page_number=9,
        ),
        DocumentBlock(
            block_id="b00003",
            text="TARGET",
            paragraph_index=3,
            page_number=9,
        ),
    ]
    document = IngestedDocument(
        filename="progress-year.pdf",
        extension=".pdf",
        sha256="progress-year",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    commitment = extract_commitments(document)[0]
    assert commitment.facts.target_year is None


def test_corrupted_multi_column_table_fragment_is_rejected() -> None:
    report = audit_text(
        "B Capital GoodsWe are working to lower those barriers through clearer "
        "standards, better tools, C Fuel- and Energy-Related Activities "
        "(Market-Based)stronger partnerships, and access to Conduct to request "
        "that suppliers purchase SAF for 5.30% D Upstream Transportation and "
        "Distributiondecarbonization solutions."
    )
    assert report.summary.commitment_count == 0


def test_goal_phrases_are_deduplicated_across_paraphrases() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text=(
                "Become carbon negative by 2030 by reducing emissions across "
                "our operations and value chain."
            ),
            paragraph_index=1,
            page_number=8,
        ),
        DocumentBlock(
            block_id="b00002",
            text=(
                "Reducing supplier emissions will advance our 2030 carbon "
                "negative commitment through procurement and partnerships."
            ),
            paragraph_index=2,
            page_number=55,
        ),
        DocumentBlock(
            block_id="b00003",
            text=(
                "Become water positive by 2030 by replenishing more water than "
                "we withdraw."
            ),
            paragraph_index=3,
            page_number=8,
        ),
        DocumentBlock(
            block_id="b00004",
            text=(
                "Our commitment to become water positive by 2030 recognizes the "
                "essential role water plays in communities."
            ),
            paragraph_index=4,
            page_number=62,
        ),
    ]
    document = IngestedDocument(
        filename="duplicates.pdf",
        extension=".pdf",
        sha256="duplicate-goals",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    commitments = extract_commitments(document)
    assert len(commitments) == 2
    assert {item.facts.target_year for item in commitments} == {2030}


def test_duplicate_merging_keeps_more_complete_target_metadata() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text=(
                "Microsoft is working in support of our 90% operational waste "
                "diversion target."
            ),
            paragraph_index=1,
            page_number=26,
        ),
        DocumentBlock(
            block_id="b00002",
            text=(
                "Microsoft is working to achieve a 90% operational waste "
                "diversion target by 2030."
            ),
            paragraph_index=2,
            page_number=37,
        ),
    ]
    document = IngestedDocument(
        filename="duplicate-metadata.pdf",
        extension=".pdf",
        sha256="duplicate-metadata",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    commitments = extract_commitments(document)
    assert len(commitments) == 1
    assert commitments[0].facts.target_year == 2030


def test_net_zero_paraphrases_merge_and_keep_baseline() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text=(
                "Achieve net-zero emissions across our operations and value "
                "chain by 2030."
            ),
            paragraph_index=1,
            page_number=4,
        ),
        DocumentBlock(
            block_id="b00002",
            text=(
                "As part of our goal to achieve net-zero emissions by 2030, "
                "we will reduce emissions versus our 2019 baseline."
            ),
            paragraph_index=2,
            page_number=5,
        ),
    ]
    document = IngestedDocument(
        filename="net-zero.pdf",
        extension=".pdf",
        sha256="net-zero",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    commitments = extract_commitments(document)
    assert len(commitments) == 1
    assert commitments[0].facts.target_year == 2030
    assert commitments[0].facts.baseline_year == 2019


def test_commitment_does_not_borrow_cross_page_boilerplate_evidence() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text="We commit to reduce operational emissions by 50% by 2030.",
            paragraph_index=1,
            page_number=1,
        ),
        DocumentBlock(
            block_id="b00002",
            text=(
                "Forward-looking statements are subject to US securities law. "
                "We undertake no obligation to update or revise publicly any "
                "forward-looking statements. The board provides general oversight."
            ),
            paragraph_index=2,
            page_number=2,
        ),
    ]
    document = IngestedDocument(
        filename="context.pdf",
        extension=".pdf",
        sha256="context-scope",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    report = audit_document(document)
    commitment = report.commitments[0]
    checks = {
        check.key: check
        for dimension in commitment.dimensions
        for check in dimension.checks
    }
    assert checks["binding"].status.value == "missing"
    assert checks["review"].status.value == "missing"
    assert checks["trigger"].status.value == "missing"
    assert all(
        evidence.page_number == 1
        for check in checks.values()
        for evidence in check.evidence
    )
