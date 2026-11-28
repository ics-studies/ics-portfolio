# AI Revisability External Multi-Format Gate

Frozen: 2026-11-28

This gate protects the AI Alignment Revisability Audit from three failure modes:

- over-reading generic governance-framework language as an adopted control;
- missing version, feedback, monitoring and uncertainty evidence in model cards;
- regressing controls already explicit in a formal policy.

## Documents

| Document | Split | Format | Purpose |
|---|---|---|---|
| NIST AI RMF 1.0 | calibration | extracted PDF text | governance-framework false-positive control |
| Formal strong policy | calibration | Markdown | complete policy regression |
| Meta Llama 3.2 model card | calibration | Markdown | model-card coverage |
| Mistral 7B Instruct v0.3 model card | evaluation | Markdown | held-out model-card evaluation |

The source URLs and SHA-256 values are recorded in `dataset.yaml`.

## Run

```powershell
ai-revisability-audit benchmark `
  benchmarks/ai_revisability_external_2026_11_28/dataset.yaml `
  --sources benchmarks/ai_revisability_external_2026_11_28 `
  --format json `
  --strict
```

The release gate requires:

- exact-grade accuracy of at least 90%;
- positive precision of at least 90%;
- positive recall of at least 85%;
- evidence coverage of 100%;
- the same thresholds in the held-out evaluation split.

This is an external-document regression gate, not independent human validation
of the product or the source organisations' governance effectiveness.
