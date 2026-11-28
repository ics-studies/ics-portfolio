# ICS Audit Tools v0.6.4 - multi-format AI evidence quality

Version `0.6.4` upgrades the AI Alignment Revisability Audit methodology to
`RFP-AI-revisability-document-v0.3.0` while keeping both products on the shared
audited MCP/API runtime.

## AI evidence quality

- Detects formal policies, model cards, constitutions, regulations and
  governance frameworks.
- Records document kind plus section-aware evidence roles and match reasons.
- Excludes contents lines, headings and other low-information fragments.
- Requires specific mechanisms rather than generic hierarchy, execution-order
  or transparency wording.
- Recognises model-card release identity, output feedback and bug-bounty routes,
  recurring evaluations and explicit limitation language.

## Validation

The new frozen gate covers 112 control decisions:

| Metric | Result |
|---|---:|
| Exact-grade accuracy | 100% |
| Positive precision | 100% |
| Positive recall | 100% |
| Predicted-positive evidence coverage | 100% |
| Held-out evaluation split | 100% exact |

The corpus includes NIST AI RMF 1.0, a formal policy, Meta Llama 3.2 and the
held-out Mistral 7B Instruct v0.3 model card.

## Compatibility

- Report schema remains `0.6.0`; document and evidence-role fields are additive.
- ESG extraction rules and commercial terms are unchanged.
- Prices, quotas, seats and refund terms remain unchanged.

## Claims boundary

The gate verifies deterministic written-evidence classification. It is not
independent human validation, assurance, legal advice or proof of operational
control effectiveness.
