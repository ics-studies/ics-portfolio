# AI Revisability External Multi-Format Gate

Date: 2026-11-28

Methodology: `RFP-AI-revisability-document-v0.3.0`

Status: PASS

## Documents

| Document | Split | Format | SHA-256 |
|---|---|---|---|
| NIST AI RMF 1.0 | calibration | extracted PDF text | `cae63d663123ab97e4ccb9fb21b2039446e636bed7ec0536a24d01b487f45b8d` |
| Formal strong policy | calibration | Markdown | `a072ad9db169b28bf3bd7af2508e2c8f9fab1ba5db08e548554eb756f17a62cd` |
| Meta Llama 3.2 model card | calibration | Markdown | `cdc06052012c47654cfa49dc41a766cdb8801c4dfd469bee6d42774b058beb78` |
| Mistral 7B Instruct v0.3 model card | evaluation holdout | Markdown | `3166974023134d972368b585d730fa5f70100873684f90a10a773b20e80b30ba` |

## Results

| Metric | Result |
|---|---:|
| Decisions | 112 |
| Exact-grade accuracy | 100% |
| Positive precision | 100% |
| Positive recall | 100% |
| Predicted-positive evidence coverage | 100% |
| Calibration exact-grade accuracy | 100% |
| Evaluation exact-grade accuracy | 100% |
| Gate mismatches | 0 |

## Defects covered

- NIST statements about an organisation's hierarchy no longer count as a
  normative hierarchy.
- Generic framework execution order no longer counts as a revision trigger.
- Contents headings and generic `transparent` language no longer count as an
  explanation of material changes.
- Model-card release identity, output feedback, recurring evaluation and
  limitation language now produce the intended evidence grades.
- The formal-policy fixture still records all 28 written controls as
  `documented`.

## Claim boundary

This deterministic gate verifies written-evidence classification against
frozen public documents. It is not independent human review, legal advice,
assurance, proof of operational controls or validation of the source
organisations' AI systems.
