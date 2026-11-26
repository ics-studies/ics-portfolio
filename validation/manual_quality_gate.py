from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = (
    ROOT / ".esg-commitment-audit-service/confidential/2027-program/"
    "brand-system-v1/manual-sources-v2"
)
PDF_ROOT = ROOT / "output/manuals-v2"
EXPECTED_PREFIXES = {f"{index:02d}" for index in range(1, 10)}
BANNED_PHRASES = {
    "Commercial MVP",
    "author-review draft",
    "Original concept and independent assessment",
    "Maturity",
    "商业 MVP",
    "原创构想与独立评价",
    "原始构想与独立评价",
    "成熟度",
}


def headings(markdown: str, level: int) -> list[str]:
    marker = "#" * level + " "
    return [
        line[len(marker) :].strip()
        for line in markdown.splitlines()
        if line.startswith(marker)
    ]


def numbered_h2(markdown: str) -> list[int]:
    values = []
    for heading in headings(markdown, 2):
        match = re.match(r"^(\d+)\.\s+", heading)
        if match:
            values.append(int(match.group(1)))
    return values


def run_gate() -> dict[str, object]:
    results: list[dict[str, object]] = []
    source_sets: dict[str, dict[str, Path]] = {"english": {}, "chinese": {}}
    for language in ("english", "chinese"):
        for path in sorted((SOURCE_ROOT / language).glob("*.md")):
            source_sets[language][path.name[:2]] = path

    checks = {
        "nine_english_sources": set(source_sets["english"]) == EXPECTED_PREFIXES,
        "nine_chinese_sources": set(source_sets["chinese"]) == EXPECTED_PREFIXES,
    }

    for prefix in sorted(EXPECTED_PREFIXES):
        pair_result: dict[str, object] = {"product": prefix}
        for language in ("english", "chinese"):
            path = source_sets[language].get(prefix)
            if path is None:
                pair_result[language] = {"exists": False}
                continue
            markdown = path.read_text(encoding="utf-8")
            h1 = headings(markdown, 1)
            h2 = headings(markdown, 2)
            numbers = numbered_h2(markdown)
            banned = sorted(
                phrase
                for phrase in BANNED_PHRASES
                if phrase.casefold() in markdown.casefold()
            )
            pair_result[language] = {
                "exists": True,
                "title": h1[0] if h1 else None,
                "h2_count": len(h2),
                "numbered_sections": numbers,
                "sequential_sections": numbers == list(range(1, len(numbers) + 1)),
                "banned_phrases": banned,
                "has_boundary_section": bool(
                    any(
                        word in heading.casefold()
                        for heading in h2
                        for word in (
                            ("limit", "boundary")
                            if language == "english"
                            else ("限制", "边界")
                        )
                    )
                ),
                "has_ip_section": bool(
                    any(
                        word in heading.casefold()
                        for heading in h2
                        for word in (
                            ("intellectual property", "licence", "license")
                            if language == "english"
                            else ("知识产权", "许可")
                        )
                    )
                ),
            }
            checks[f"{prefix}_{language}_single_h1"] = len(h1) == 1
            checks[f"{prefix}_{language}_sequential_h2"] = numbers == list(
                range(1, len(numbers) + 1)
            )
            checks[f"{prefix}_{language}_clear_boundary"] = pair_result[language][
                "has_boundary_section"
            ]
            checks[f"{prefix}_{language}_ip_notice"] = pair_result[language][
                "has_ip_section"
            ]
            checks[f"{prefix}_{language}_no_internal_phrases"] = not banned
        if all(source_sets[language].get(prefix) for language in source_sets):
            checks[f"{prefix}_bilingual_section_parity"] = (
                pair_result["english"]["h2_count"] == pair_result["chinese"]["h2_count"]
            )
        results.append(pair_result)

    pdf_results = []
    for language in ("english", "chinese"):
        folder = PDF_ROOT / language
        pdfs = sorted(folder.glob("*_v2.pdf")) if folder.exists() else []
        pdf_results.append(
            {
                "language": language,
                "count": len(pdfs),
                "files": [path.name for path in pdfs],
                "all_nonempty": all(path.stat().st_size > 10_000 for path in pdfs),
            }
        )
        checks[f"{language}_nine_pdfs"] = len(pdfs) == 9
        checks[f"{language}_pdfs_nonempty"] = all(
            path.stat().st_size > 10_000 for path in pdfs
        )

    return {
        "gate": "ics_bilingual_manual_quality",
        "date": date.today().isoformat(),
        "summary": {
            "checks": len(checks),
            "passed": sum(checks.values()),
            "failed": len(checks) - sum(checks.values()),
        },
        "checks": checks,
        "products": results,
        "pdfs": pdf_results,
        "claim_boundary": (
            "This gate verifies structure, bilingual pairing, prohibited legacy "
            "phrasing and non-empty PDF creation. It does not replace author "
            "substantive review."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    report = run_gate()
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if report["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
