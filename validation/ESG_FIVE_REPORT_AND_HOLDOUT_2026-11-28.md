# ESG Five-Report Repair and Post-Freeze Holdout

Date: 2026-11-28

## Decision

The five-report repair gate passes. The separate Vornado 2024 holdout fails.
The repaired build is therefore not approved for paid release, Cloudflare
deployment or Gumroad publication.

## Five-report repair gate

| Report | Candidates | Valid | False positives | Duplicates | Precision | Duplicate rate |
|---|---:|---:|---:|---:|---:|---:|
| Microsoft 2026 | 10 | 10 | 0 | 0 | 100% | 0% |
| Google 2023, pages 1-100 | 9 | 9 | 0 | 0 | 100% | 0% |
| Google 2025, pages 1-100 | 2 | 2 | 0 | 0 | 100% | 0% |
| Apple Environmental Progress 2025, pages 1-100 | 12 | 12 | 0 | 0 | 100% | 0% |
| Apple CDP 2025, pages 1-100 | 2 | 2 | 0 | 0 | 100% | 0% |
| **Total** | **35** | **35** | **0** | **0** | **100%** | **0%** |

The repaired reports cover four structure bands: low, limited, moderate and
high. The previous collapse of all candidates into one limited band no longer
occurs in these reports.

## Post-freeze holdout

Source: Vornado Realty Trust, 2024 Sustainability Report, SEC 8-K Exhibit 99.2
filed 2025-04-09.

| Metric | Result | Threshold | Status |
|---|---:|---:|---|
| Candidates | 17 | — | — |
| Valid current-company commitments | 2 | — | — |
| False positives | 15 | — | — |
| Duplicates | 0 | — | — |
| Unique-candidate precision | 11.76% | at least 90% | Fail |
| Duplicate rate | 0% | below 5% | Pass |

The holdout failures cluster as follows:

- contents fragments and running headers;
- historical progress and 2019 commitment references;
- quotations and historical case descriptions;
- garbled goals/progress table extraction;
- governance processes and management controls;
- a mixed emissions data table containing a later out-of-scope target;
- UN Sustainable Development Goal texts;
- external legal requirements such as Local Law 97.

## Claim boundary

The passing five-report result applies only to the 35 candidates emitted by the
current extractor on those named documents. It does not establish
full-document recall or general holdout performance. The Vornado result is
recorded as a frozen failure and must not be used to present the product as
commercially ready.

## Next engineering cycle

The next cycle should address table-cell reconstruction, TOC/running-header
removal, quote/context detection, external-requirement attribution, and
section-aware segmentation before another paid-release decision. A new unseen
holdout should be reserved for validation after those repairs.
