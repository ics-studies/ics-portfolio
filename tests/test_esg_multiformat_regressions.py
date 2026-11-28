from __future__ import annotations

from pathlib import Path

import pytest

from esg_commitment_audit.api import audit_bytes
from esg_commitment_audit.extractor import extract_commitments
from esg_commitment_audit.ingest import ingest_bytes

FIXTURES = Path("tests/fixtures/esg_multiformat_regression")


def _audit_fixture(name: str):
    path = FIXTURES / name
    return audit_bytes(path.read_bytes(), path.name)


def _extract_fixture(name: str):
    path = FIXTURES / name
    return extract_commitments(ingest_bytes(path.read_bytes(), path.name))


@pytest.mark.parametrize(
    "fixture_name",
    (
        "web-summary.md",
        "target-card.md",
        "qa-cdp.md",
        "full-report-excerpt.md",
    ),
)
def test_each_esg_format_keeps_only_the_current_company_target(
    fixture_name: str,
) -> None:
    report = _audit_fixture(fixture_name)

    assert report.summary.commitment_count == 1
    commitment = report.commitments[0]
    assert commitment.facts.target_year == 2030
    assert commitment.facts.target_percentages == [50.0]
    assert "50%" in commitment.text


def test_web_summary_filters_historical_and_third_party_statements() -> None:
    text = _audit_fixture("web-summary.md").commitments[0].text.casefold()

    assert "92%" not in text
    assert "iea" not in text


def test_target_card_uses_adjacent_baseline_metadata() -> None:
    commitment = _audit_fixture("target-card.md").commitments[0]

    assert commitment.facts.baseline_year == 2019


def test_qa_filters_sbti_validation_from_company_commitment() -> None:
    text = _audit_fixture("qa-cdp.md").commitments[0].text.casefold()

    assert "we commit" in text
    assert "sbti validated" not in text


def test_full_report_merges_summary_and_detail_sections() -> None:
    records = _extract_fixture("full-report-excerpt.md")

    assert len(records) == 1
    assert records[0].duplicate_evidence
    combined = " ".join(
        [records[0].text] + [item.text for item in records[0].duplicate_evidence]
    ).casefold()
    assert "summary:" in combined
    assert "detailed target:" in combined
    assert "government target" not in combined
    assert "methodology" not in combined
    assert "provide training" not in combined
