# AI Revisability External Validation v0.6.4

Version 0.6.4 was evaluated against a frozen 112-decision gate using four
official or controlled written-governance documents.

## Sources

| Source | Format | Role | SHA-256 |
|---|---|---|---|
| [NIST AI RMF 1.0](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf) | extracted PDF text | calibration | `cae63d663123ab97e4ccb9fb21b2039446e636bed7ec0536a24d01b487f45b8d` |
| Formal strong policy | Markdown | calibration | `a072ad9db169b28bf3bd7af2508e2c8f9fab1ba5db08e548554eb756f17a62cd` |
| [Meta Llama 3.2 model card](https://github.com/meta-llama/llama-models/blob/main/models/llama3_2/MODEL_CARD.md) | Markdown | calibration | `cdc06052012c47654cfa49dc41a766cdb8801c4dfd469bee6d42774b058beb78` |
| [Mistral 7B Instruct v0.3 model card](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/raw/main/README.md) | Markdown | held-out evaluation | `3166974023134d972368b585d730fa5f70100873684f90a10a773b20e80b30ba` |

## Results

| Metric | Result |
|---|---:|
| Decisions | 112 |
| Exact-grade accuracy | 100% |
| Positive precision | 100% |
| Positive recall | 100% |
| Evidence coverage | 100% |
| Held-out exact-grade accuracy | 100% |
| Gate mismatches | 0 |

The gate specifically verifies that generic organisational hierarchy,
execution-order and transparency statements do not become policy controls; it
also verifies detection of model-card version, feedback, recurring evaluation
and limitation evidence.

## Claim boundary

This is a deterministic external-document regression gate. It is not
independent human validation, assurance, legal advice, a model-safety test or
proof that a source organisation operates the controls described in its
document.
