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
                "final assembly manufacturing sites by 2032."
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


def test_expired_only_target_is_not_a_current_commitment() -> None:
    report = audit_text(
        "Achieve UL 2799 Zero Waste to Landfill certification at all final "
        "assembly manufacturing sites by 2022."
    )
    assert report.summary.commitment_count == 0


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


def test_target_year_label_controls_expired_target_in_same_block() -> None:
    report = audit_text("Target year: 2022. We will reduce emissions by 50 percent.")
    assert report.summary.commitment_count == 0


def test_vague_program_description_without_measure_is_not_a_commitment() -> None:
    report = audit_text(
        "Zero waste Minimizing overall waste generated and working to eliminate "
        "waste sent to landfill from our manufacturing supply chain, corporate "
        "offices, data centers, and retail stores."
    )
    assert report.summary.commitment_count == 0


def test_product_clean_energy_summary_and_project_description_merge() -> None:
    report = audit_text(
        "Our goal is to match 100 percent of our product energy use in "
        "gigawatt-hours with clean energy, including in 2024, our Mac mini and "
        "carbon neutral Apple Watch models. Project description To meet our "
        "Apple 2030 goal, we aim to generate enough clean energy to match the "
        "annual electricity consumption of our products used by customers."
    )
    assert report.summary.commitment_count == 1
    assert report.commitments[0].facts.target_year == 2030


def test_descriptive_supplier_access_and_also_work_are_not_commitments() -> None:
    report = audit_text(
        "Suppliers at these locations can also access tools to improve waste "
        "management and, in some cases, onsite support. We also work to reduce "
        "complex waste streams, including chemical waste generated during "
        "manufacturing."
    )
    assert report.summary.commitment_count == 0


def test_toc_and_repeated_running_header_are_not_commitments() -> None:
    report = audit_text(
        "16 Vision 2030 18 Goals & Progress 24 Environmental Results 2024 "
        "30 Renewable Energy 31 Building Decarbonization Tool 32 Environmental "
        "Management System 35 Results by Region 44 Energy Efficiency Programs "
        "47 Energy Progress 50 Sustainable Development 56 Nature 58 Path to Zero "
        "Waste 60 Water Sustainability Report 2024 Sustainability Report 2024 "
        "Reduce energy through future projects."
    )
    assert report.summary.commitment_count == 0


def test_quote_and_historical_case_are_not_commitments() -> None:
    report = audit_text(
        "We support our carbon neutrality goal.” — Lauren Moss, SVP, Chief "
        "Sustainability Officer In the 2021 Empire Building Challenge award, "
        "we developed a road map to carbon neutrality by 2030."
    )
    assert report.summary.commitment_count == 0


def test_external_law_and_sdg_targets_are_not_company_commitments() -> None:
    report = audit_text(
        "Local Law 97: A New York City law that places carbon caps on buildings, "
        "with the goal of reducing emissions 40% by 2030 and 80% by 2050. "
        "By 2030, increase substantially the share of renewable energy in the "
        "global energy mix 7.2."
    )
    assert report.summary.commitment_count == 0


def test_serialized_target_and_progress_table_dump_is_rejected() -> None:
    report = audit_text(
        "Procurement and Responsible Contracting 59% 75% of commercial waste "
        "diverted by 2030 2024 Progress: Goal: 2024 Progress: 79% 75% 2024 "
        "Progress 36% GOAL ACHIEVED Goal: 30% reduction by 2030 below 2019."
    )
    assert report.summary.commitment_count == 0


def test_accounting_basis_statement_is_not_a_commitment() -> None:
    report = audit_text(
        "Because the market-based approach reflects progress on our Vision 2030 "
        "carbon neutrality commitment, we will rely on the market-based approach "
        "for reporting on our emissions related goals and targets."
    )
    assert report.summary.commitment_count == 0


def test_external_imo_strategy_and_roman_numeral_targets_are_not_company_commitments() -> None:
    report = audit_text(
        "The IMO Revised GHG Strategy sets out absolute reduction levels of "
        "ambition. (ii) to reduce total annual GHG emissions by at least 70% "
        "by 2040 compared with 2008."
    )
    assert report.summary.commitment_count == 0


def test_regulatory_reporting_procedure_is_not_an_esg_target() -> None:
    report = audit_text(
        "For this reason, UBS will publish sustainability and climate risk "
        "metrics required pursuant to FINMA Circular 2016/1 in a supplement "
        "to the Annual Report in the third quarter of 2024."
    )
    assert report.summary.commitment_count == 0


def test_target_review_and_method_assessment_are_not_new_commitments() -> None:
    report = audit_text(
        "In 2024, we will be reviewing our 2025 scope 1 and 2 target for "
        "achievability. The time lag between exposure and emissions can be "
        "explained by annual reporting cycles. – assessing estimated emissions "
        "reductions by 2030."
    )
    assert report.summary.commitment_count == 0


def test_governance_risk_reporting_and_third_party_estimates_are_rejected() -> None:
    report = audit_text(
        "The Group Risk Report covers high and medium sustainability-risk "
        "transactions every month. The World Economic Forum estimates that "
        "USD 58 trillion of economic value depends on nature."
    )
    assert report.summary.commitment_count == 0


def test_performance_scorecards_and_quarterly_governance_updates_are_rejected() -> None:
    report = audit_text(
        "Governance considerations: the Group CEO and GEB performance "
        "scorecards include sustainability objectives. This quarterly report "
        "included divisional and legal entity breakdowns and an update on "
        "major regulatory developments."
    )
    assert report.summary.commitment_count == 0


def test_vendor_net_zero_summary_and_bullet_are_deduplicated() -> None:
    report = audit_text(
        "Engage with our GHG key vendors for 100% of them to declare their "
        "emissions and set net-zero aligned goals by 2026, and reduce their "
        "scope 1 and 2 emissions in line with net-zero trajectories by 2035. "
        "– engaging with our GHG key vendors, for 100% of them to declare "
        "their emissions and set net-zero aligned goals by 2026, and reduce "
        "their scope 1 and 2 emissions in line with net-zero trajectories by 2035."
    )
    assert report.summary.commitment_count == 1


def test_vendor_goal_merges_when_progress_percentage_differs_from_target() -> None:
    report = audit_text(
        "Engage with our GHG key vendors for 100% of them to declare "
        "net-zero aligned goals by 2026, with 70% completing disclosures, and "
        "reduce scope 1 and 2 emissions in line with net-zero trajectories by "
        "2035. – engaging with our GHG key vendors, for 100% of them to declare "
        "net-zero aligned goals by 2026 and reduce scope 1 and 2 emissions in "
        "line with net-zero trajectories by 2035."
    )
    assert report.summary.commitment_count == 1


def test_plan_to_develop_future_targets_is_not_itself_a_target() -> None:
    report = audit_text(
        "We will continue to assess material sectors annually and aim to develop "
        "additional targets for the remaining material sectors as methodologies "
        "become available."
    )
    assert report.summary.commitment_count == 0


def test_external_ndc_sector_target_is_not_a_company_commitment() -> None:
    report = audit_text(
        "Mexico's Nationally Determined Contribution (NDC): ~38% renewable "
        "energy by 2030 for the energy sector."
    )
    assert report.summary.commitment_count == 0


def test_project_description_with_additional_it_will_is_rejected() -> None:
    report = audit_text(
        "The new plant will produce lower-emission steel. Additionally, it will "
        "incorporate technologies to improve energy efficiency and operate with "
        "renewable energy by 2030."
    )
    assert report.summary.commitment_count == 0


def test_hot_rolling_target_summary_and_sdg_repetition_are_deduplicated() -> None:
    report = audit_text(
        "To reduce the emission intensity rate per ton of hot-rolled steel by "
        "15% by 2030 compared to a 2023 baseline, considering Scopes 1, 2 and "
        "3. In 2024, Ternium updated its 2030 decarbonization target to a 15% "
        "reduction in intensity up to hot rolling from the 2023 baseline, "
        "considering Scopes 1, 2, and 3."
    )
    assert report.summary.commitment_count == 1


def test_hot_rolling_renewable_target_merges_but_new_plant_target_remains_distinct() -> None:
    report = audit_text(
        "To achieve a 40% share of renewable energy in purchased electricity "
        "by 2030 up to the hot-rolling process. Ternium aims to achieve a 41% "
        "share of renewable energy in purchased electricity for the hot-rolling "
        "process by 2030. Ternium's strategy output includes 34% renewable "
        "electricity purchased by 2030 up to hot rolling and 50% at the new "
        "steelmaking facility in Pesquería."
    )
    assert report.summary.commitment_count == 2


def test_external_voluntary_initiative_reporting_is_not_a_commitment() -> None:
    report = audit_text(
        "We also report against the Extractive Industries Transparency Initiative "
        "and the Voluntary Principles on Security and Human Rights and make an "
        "annual submission under the UN Global Compact."
    )
    assert report.summary.commitment_count == 0


def test_project_assessment_followed_by_annual_review_is_descriptive() -> None:
    report = audit_text(
        "At Iduapriem, a biodiversity assessment and development of the "
        "Biodiversity Management Plan late in 2023 will be followed up with an "
        "annual review of its IUCN Red List species conservation status."
    )
    assert report.summary.commitment_count == 0


def test_third_party_progress_reporting_briefly_does_not_create_target() -> None:
    report = audit_text(
        "In 2024, Centamin made notable progress toward their target, decreasing "
        "total Scope 1 and 2 GHG emissions by 10%, compared to their 2021 base "
        "year, whilst progressing the grid connection project."
    )
    assert report.summary.commitment_count == 0


def test_gri_assurance_and_index_fragments_are_not_commitments() -> None:
    report = audit_text(
        "GRI 1 used GRI 1: Foundation 2021 GRI 14: Mining Sector 2024. IBIS "
        "conducted an independent third-party assurance engagement in relation "
        "to selected sustainability information in the Sustainability Report. "
        "AR: Annual remuneration report p130 GRI 3: Material Topics 2021 3-3."
    )
    assert report.summary.commitment_count == 0


def test_net_zero_parent_and_interim_scope12_target_are_deduplicated() -> None:
    report = audit_text(
        "Our intention remains to achieve net zero Scope 1 and Scope 2 GHG "
        "emissions by 2050, with an interim milestone of a 30% reduction of "
        "absolute Scope 1 and Scope 2 GHG emissions from a 2021 baseline. "
        "These are important milestones to achieve a 30% reduction in absolute "
        "Scope 1 and Scope 2 GHG emissions by 2030, compared to a 2021 baseline."
    )
    assert report.summary.commitment_count == 1


def test_global_energy_mix_sdg_target_is_rejected_without_company_subject() -> None:
    report = audit_text(
        "By 2030, increase substantially the share of renewable energy in the "
        "global energy mix 7."
    )
    assert report.summary.commitment_count == 0


def test_annual_report_reference_and_quote_are_not_commitments() -> None:
    report = audit_text(
        'More information on our approach to governance is available in the UK '
        'Annual Report and 20-F report. "Our governance structures demonstrate '
        'our commitment to high standards of business integrity and ethics."'
    )
    assert report.summary.commitment_count == 0


def test_carbon_reduction_pipeline_tracking_is_descriptive() -> None:
    report = audit_text(
        "Carbon emissions reduction pipeline: a pipeline of initiatives are "
        "being tracked to help ensure successful implementation, with the "
        "majority delivering benefits by 2027."
    )
    assert report.summary.commitment_count == 0


def test_report_suite_section_role_blocks_risk_and_leadership_goals() -> None:
    blocks = [
        DocumentBlock(
            block_id="b00001",
            text=(
                "Risk continued 26 BHP Annual Report 2026 Sustainability-related "
                "risks. We aim to reduce operational emissions by 30% by FY2030."
            ),
            paragraph_index=1,
        ),
        DocumentBlock(
            block_id="b00002",
            text=(
                "Chair's review Your Board is on track to meet our FY2030 "
                "operational emissions target."
            ),
            paragraph_index=2,
        ),
    ]
    document = IngestedDocument(
        filename="suite.html",
        extension=".html",
        sha256="suite-roles",
        character_count=sum(len(block.text) for block in blocks),
        blocks=blocks,
    )
    assert extract_commitments(document) == []


def test_cross_document_report_reference_is_not_a_commitment() -> None:
    report = audit_text(
        "As outlined in our Annual Report 2025, this Sustainability Report forms "
        "part of the Annual Reporting Suite and should be read together with the "
        "forward-looking statements disclaimer."
    )
    assert report.summary.commitment_count == 0


def test_progress_status_and_policy_method_statements_are_rejected() -> None:
    report = audit_text(
        "For FY2026, our reported Scope 3 emissions used as a proxy totalled "
        "383 MtCO2-e. We monitor annual emissions against the FY2020 baseline. "
        "BHP will not use regulatory carbon credits when determining whether "
        "we have achieved our FY2030 target."
    )
    assert report.summary.commitment_count == 0


def test_clear_suite_targets_in_commitment_sections_survive() -> None:
    report = audit_text(
        "Sustainability Report continued Climate change. We have made a First "
        "Movers Coalition commitment that, by CY2030, 10% of our total products "
        "shipped on time charter vessels will be shipped using zero GHG emission "
        "fuels."
    )
    assert report.summary.commitment_count == 1


def test_management_committee_cadence_is_governance_not_a_commitment() -> None:
    report = audit_text(
        "Our Vice President of Group Compliance reports quarterly to the Board "
        "Risk and Audit Committee and meets at least annually with the Committee "
        "Chair."
    )
    assert report.summary.commitment_count == 0


def test_current_renewable_electricity_usage_and_financial_effects_are_rejected() -> None:
    report = audit_text(
        "Renewable electricity usage across BHP operated assets globally 80%. "
        "Through targeted trials, we aim to build confidence in diesel "
        "displacement technologies. Anticipated financial effects include lease "
        "liabilities of US$43 million and balance sheet amounts related to "
        "renewable electricity power purchase agreements."
    )
    assert report.summary.commitment_count == 0


def test_country_commitment_and_tax_strategy_reference_are_external() -> None:
    report = audit_text(
        "Chile – has committed to a GHG emissions maximum by 2025, absolute GHG "
        "emissions of 95 MtCO2-e by 2030 and carbon neutrality by CY2050. In "
        "addition, we publish our Tax Strategy annually in accordance with the "
        "UK Finance Act 2016."
    )
    assert report.summary.commitment_count == 0


def test_pdf_contents_tabs_and_directors_report_labels_are_rejected() -> None:
    report = audit_text(
        "Corporate Governance (includes the Directors’ report) Annual Financial "
        "Statements (AFS)"
    )
    assert report.summary.commitment_count == 0


def test_historical_supplier_assessment_activity_is_rejected() -> None:
    report = audit_text(
        "In mid 2025, we engaged an independent third-party specialist to assess "
        "500 high-risk suppliers on a continuous monitoring basis and to assess "
        "7,500 suppliers annually."
    )
    assert report.summary.commitment_count == 0


def test_risk_score_matrix_is_not_a_commitment() -> None:
    report = audit_text(
        "Score Band Very Low Risk Proceed with transaction Low Risk Proceed with "
        "transaction Moderate Risk Proceed with caution and monitor closely High "
        "Risk Proceed with caution and monitor regularly Not Rated Insufficient "
        "information to assign a risk score."
    )
    assert report.summary.commitment_count == 0


def test_third_party_certification_requirements_are_not_company_targets() -> None:
    report = audit_text(
        "As an advanced energy performance certification, NextGen requires a "
        "building to earn an ENERGY STAR score of 75 or higher, meet GHG "
        "emissions intensity targets and source at least 30% of total energy "
        "from renewable means."
    )
    assert report.summary.commitment_count == 0


def test_historical_achievement_showcasing_commitment_is_not_a_new_target() -> None:
    report = audit_text(
        "The achievement marks a remarkable transformation from the property's "
        "2018 baseline of only 51% diversion, showcasing Vornado's operational "
        "excellence and commitment to a zero-waste culture."
    )
    assert report.summary.commitment_count == 0


def test_action_effectiveness_and_base_year_definitions_are_not_targets() -> None:
    report = audit_text(
        "These actions have worked in tandem with disseminating complex "
        "information on GHG reduction requirements, enabling us to achieve "
        "decarbonization by 2030. All GHG emission Scopes have base years of "
        "2019, aligned with our SBTi commitment and Vision 2030 plan."
    )
    assert report.summary.commitment_count == 0


def test_as_of_progress_and_commitment_progress_labels_are_rejected() -> None:
    report = audit_text(
        "Science Based Targets As of 2022, we have reduced Scope 1 and Scope 2 "
        "emissions by 54% over our 2019 baseline. Environmental is our progress "
        "on this commitment in 2022, with energy efficiency as the prioritized "
        "step."
    )
    assert report.summary.commitment_count == 0


def test_handbook_policy_and_annual_esg_report_reference_are_rejected() -> None:
    report = audit_text(
        "Our grievance policy is in our employee handbook, which employees must "
        "review and acknowledge annually. Metrics and targets are reflected in "
        "the Environmental Results section of our annual ESG report."
    )
    assert report.summary.commitment_count == 0


def test_state_government_commitment_is_not_company_commitment() -> None:
    report = audit_text(
        "For example, New York State has committed to have its grid electricity be 70% "
        "carbon free by 2030 and 100% by 2040."
    )
    assert report.summary.commitment_count == 0


def test_energy_efficiency_target_summary_and_detail_are_deduplicated() -> None:
    report = audit_text(
        "Vornado has a longstanding commitment of increasing its energy efficiency "
        "50% by 2030 using a 2009 base year. Energy efficiency is the prioritized "
        "component of Vision 2030 with a goal of reducing 50% below a 2009 base "
        "year by 2030."
    )
    assert report.summary.commitment_count == 1


def test_graphic_fragments_and_project_feature_lists_are_rejected() -> None:
    report = audit_text(
        "PROMOTING ECOLOGICAL HEALTH 50% REDUCTION BY 2030 NYC GRID TODAY. "
        "Important considerations include delivery of zero-carbon electricity, "
        "new electric chillers, triple-pane glass, building controls and green "
        "space."
    )
    assert report.summary.commitment_count == 0


def test_zero_waste_strategy_fragments_without_measure_are_rejected() -> None:
    report = audit_text(
        "Zero waste design guidelines that include organics diversion for all "
        "office and retail spaces. Zero waste strategies and recycling."
    )
    assert report.summary.commitment_count == 0


def test_past_supplier_commitment_introduction_is_not_a_current_company_target() -> None:
    report = audit_text(
        "Introduced supplier commitments to abate at least 90% of their "
        "facilitywide F-GHG emissions in support of our Apple 2030 goal."
    )
    assert report.summary.commitment_count == 0


def test_vornado_current_company_commitments_survive_structural_filters() -> None:
    report = audit_text(
        "VISION 2030 is Vornado’s commitment to reach carbon neutrality by 2030. "
        "Energy efficiency is the prioritized component of Vision 2030 with a "
        "goal of reducing consumption 50% below a 2009 base year by 2030. "
        "Vornado has also committed to ULI Greenprint's Net Zero by 2050 goal. "
        "As a member of EP100, Vornado has committed to improving energy "
        "productivity by 50% by 2030 relative to a 2009 baseline. "
        "Vornado has recently committed to a target to reduce embodied carbon "
        "intensity for new development projects by 10%. "
        "Vornado has established a target of 75% waste diversion from landfill "
        "and incineration by 2030."
    )
    assert report.summary.commitment_count >= 5


def test_water_target_summary_and_table_forms_stabilize_to_one_candidate() -> None:
    report = audit_text(
        "In 2021, we announced our commitment to water stewardship: we aim to "
        "replenish 120% of the freshwater volume we consume across our offices "
        "and data centers by 2030. Replenish 120% of the freshwater volume we "
        "consume, on average, across our offices and data centers by 2030."
    )
    assert report.summary.commitment_count == 1


def test_recurring_annual_water_target_does_not_borrow_nearby_2030_year() -> None:
    report = audit_text(
        "In 2021, we announced our commitment to water stewardship: we aim to "
        "replenish 120% of the freshwater volume we consume across our offices "
        "and data centers by 2030. In addition to focusing on responsible water "
        "use within our operations, we aim to replenish 20% more freshwater than "
        "we consume each year."
    )
    assert report.summary.commitment_count == 2
    annual = next(
        item for item in report.commitments if "each year" in item.text
    )
    assert annual.facts.target_year is None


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
