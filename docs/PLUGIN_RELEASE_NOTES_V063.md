# ICS Audit Tools v0.6.3 - extraction and evidence repair

This release hardens ESG commitment extraction and source-linked evidence
aggregation. It does not change the report schema, AI policy controls,
commercial plans, prices, quotas, seats or refund terms.

## ESG Commitment Audit

- Reconstructs PDF tables by row and column geometry so target and progress
  values remain attached to the correct commitment.
- Keeps commitment-level evidence on the same page as the commitment and
  prevents report-wide boilerplate from becoming proof for an individual
  promise.
- Filters historical ranges, achieved-outcome statements, definitions and
  footnotes that are not forward-looking commitments.
- Deduplicates commitments by goal, scope and target period while retaining
  compatible metadata.
- Recovers target years from nearby chart markers when the prose omits a year.
- Supports percentages above 100%, including net-positive replenishment goals.
- Propagates rotated-text warnings into machine-readable `parse_warnings`.

The methodology version is `CRV-ESG-structure-v0.2`; the ESG rule pack is
`0.3.0`.

## AI Alignment Revisability Audit

The AI policy controls, report format and hosted review workflow are unchanged.
Version `0.6.3` keeps the two independently installable plugins on the same
audited MCP/API runtime revision.

## Validation

The final regression run covers the Microsoft 2026 sustainability report and
the Google 2022 holdout sample:

| Sample | Commitments | Precision | Target recall | Duplicates | False positives |
|---|---:|---:|---:|---:|---:|
| Microsoft 2026 | 12 | 100% | 100% | 0 | 0 |
| Google 2022 holdout | 21 | 100% | 100% | 0 | 0 |

The Microsoft sample propagated all six rotated-text warnings. The Google
sample contained no rotated-text warnings.

## Install

AI:

```powershell
codex plugin marketplace add ics-studies/ai-alignment-revisability-audit --ref main
codex plugin add ai-alignment-revisability-audit@ics-studies-ai-audit
```

ESG:

```powershell
codex plugin marketplace add ics-studies/esg-commitment-audit --ref main
codex plugin add esg-commitment-audit@ics-studies-esg-audit
```

## Claims boundary

These products review written governance and commitment structure plus
submitted evidence. They do not certify AI safety, alignment, legal
compliance, assurance, environmental performance or the truth of an
organisation's claims.
