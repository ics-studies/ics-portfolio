# ESG Commitment Audit v0.6.3

Version `0.6.3` hardens commitment extraction and source-linked evidence
aggregation in long ESG and climate reports.

## What changed

- Reconstructs PDF tables by row and column geometry so target and progress
  values remain attached to the correct commitment.
- Keeps commitment-level evidence on the commitment page and prevents
  report-wide boilerplate from proving an individual promise.
- Filters historical ranges, achieved outcomes, definitions and footnotes.
- Deduplicates by goal, scope and target period while retaining compatible
  metadata.
- Recovers target years from nearby chart markers and supports percentages
  above 100%.
- Propagates rotated-text warnings into machine-readable `parse_warnings`.

The methodology version is `CRV-ESG-structure-v0.2`; the rule pack is `0.3.0`.

## Validation

| Sample | Commitments | Precision | Target recall | Duplicates | False positives |
|---|---:|---:|---:|---:|---:|
| Microsoft 2026 | 12 | 100% | 100% | 0 | 0 |
| Google 2022 holdout | 21 | 100% | 100% | 0 | 0 |

The Microsoft sample retained all six rotated-text warnings. The Google sample
contained none. Neither sample produced report-wide boilerplate evidence.

## Install

```powershell
codex plugin marketplace add ics-studies/esg-commitment-audit --ref main
codex plugin add esg-commitment-audit@ics-studies-esg-audit
$env:ICS_AUDIT_API_KEY = "<ESG API key>"
```

## Release artifact

`esg-commitment-audit-0.6.3-plugin.zip`

SHA-256:
`bdbafc3bb5b84da06e63902b0731205e7e3f15e73c01d407cc91eb8c24f641a0`

## Product boundary

The audit reviews written commitments and source evidence. It does not verify
emissions, decide greenwashing, certify reporting compliance or replace
assurance, legal or investment advice.
