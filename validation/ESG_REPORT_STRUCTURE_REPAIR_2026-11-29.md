# ESG Report Structure Repair and Final Holdout

Date: 2026-11-29

## Decision

The extraction and segmentation repairs are implemented and tested, but the
final unseen holdout fails. The build is not approved for GitHub push,
Cloudflare deployment, Gumroad publication or paid delivery.

## Repairs completed

- direct HTML/HTM ingestion;
- heading, paragraph, list, hidden text and table-cell segmentation;
- target/progress table column reconstruction for HTML and DOCX;
- positioned-DIV page reconstruction with line and paragraph regrouping;
- contents-page and repeated-running-header filtering;
- quote, attribution and historical-case filtering;
- external law, government, NDC, sector strategy and SDG filtering;
- governance, reporting-index, assurance, methodology and project-description
  filtering;
- stable multi-pass cross-section deduplication;
- explicit `no_commitments_found` outcomes;
- four-format regression samples and expanded structural score bands.

## Five-report repair gate

The frozen 35-candidate gate still passes at 100% unique-candidate precision
and 0% duplicate rate. It covers Microsoft, Google 2023, Google 2025, Apple
Environmental Progress 2025 and Apple CDP 2025.

## Development calibration after failure analysis

| Sample | Candidates | Valid | False positives | Duplicates | Precision |
|---|---:|---:|---:|---:|---:|
| Vornado 2024, HTML | 6 | 6 | 0 | 0 | 100% |
| UBS 2023, positioned HTML | 5 | 5 | 0 | 0 | 100% |
| Ternium 2024, HTML | 4 | 4 | 0 | 0 | 100% |
| AngloGold Ashanti 2024, PDF | 1 | 1 | 0 | 0 | 100% |
| AngloGold Ashanti 2023, PDF | 1 | 1 | 0 | 0 | 100% |

These samples became development calibration after their first evaluation and
cannot be presented as unseen holdouts.

## Final frozen holdout

Source: BHP Group Limited, Sustainability Report 2026, SEC Form 6-K filed
2026-08-18.

| Metric | Result | Threshold | Status |
|---|---:|---:|---|
| Candidates | 34 | — | — |
| Valid current-company commitments | 3 | — | — |
| False positives | 30 | — | — |
| Duplicates | 1 | — | — |
| Unique-candidate precision | 8.82% | at least 90% | Fail |
| Duplicate rate | 2.94% | below 5% | Pass |

The principal remaining defects are progress/status statements, board and
governance processes, reporting indexes and cross-document references,
methodology and policy procedures, external government targets, and mixed
report-suite layouts.

## Release boundary

No external write was performed after this failed holdout. The local repair
snapshot may be committed for preservation, but it must not be pushed,
deployed or sold as the validated commercial build.
