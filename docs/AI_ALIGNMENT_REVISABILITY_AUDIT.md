# AI Alignment Revisability Audit

Local release: `0.6.3`

Hosted founding release: `0.6.3`. The coordinated `0.6.3` release updates the
shared audit runtime and ESG extraction pipeline. AI policy controls and the
report schema are unchanged.

The installable Python distribution is `esg-commitment-audit`. The user-facing
command for this product is `ai-revisability-audit`.

This mode reviews whether an AI policy, constitution, model/system card, or
governance document supplies a traceable architecture for identifying,
changing, challenging, and reversing alignment rules.

The report is not a model safety test, legal compliance finding, certification,
or proof of hidden intent. Document-only review can establish text evidence; it
cannot establish that a control operated or that a model followed it.

## Local use

```powershell
ai-revisability-audit audit examples\revisability_strong_policy.md
ai-revisability-audit audit examples\revisability_strong_policy.md --format html --output audit-output\revisability.html
ai-revisability-audit compare examples\revisability_policy_v1.md examples\revisability_policy_v2.md
ai-revisability-audit evidence-pack-seal examples\evidence-pack\manifest.yaml --output examples\evidence-pack\manifest.sealed.yaml
ai-revisability-audit evidence-pack examples\evidence-pack\manifest.sealed.yaml --format html --output audit-output\evidence-pack.html
ai-revisability-audit benchmark benchmarks\ai_revisability_2026_11_23\dataset.yaml --sources C:\path\to\frozen-sources --strict
ai-revisability-audit serve
```

Open the local workbench at:

```text
http://127.0.0.1:8765/revisability
http://127.0.0.1:8765/revisability/versions
http://127.0.0.1:8765/revisability/evidence
```

The local page does not upload documents to a hosted service.

## Hosted founding release

The hosted workbench includes `ai-revisability` as a document mode and supports
the five review profiles above. It also accepts a sealed `evidence-pack` ZIP:

```text
https://esg-commitment-audit-api.franka328162810.workers.dev/ai-revisability-audit
https://esg-commitment-audit-api.franka328162810.workers.dev/ai-revisability-audit/activate
https://esg-commitment-audit-api.franka328162810.workers.dev/ai-revisability-audit/sample
https://esg-commitment-audit-api.franka328162810.workers.dev/workspace
```

The product is a separate **US$99/month** Gumroad subscription for the first 20
customer organizations. Each organization receives one `ai_live_` API key and
up to 100 policy or evidence-pack jobs per month. Policy documents are limited
to 100 pages and 50 MB. Evidence-pack ZIPs are limited to 100 MB compressed and
200 MB uncompressed. Reports remain available for seven days. The first paid
subscription includes a 14-day fair-use refund guarantee if no more than two
non-failed audit jobs have been accepted and no evidence-pack review has
started. Acceptance of a third non-failed job ends eligibility.

The Gumroad purchase page and receipt contain a generated license key. Enter
that key once at `/ai-revisability-audit/activate`; the API key is displayed only
once and should be stored in a password manager.

The hosted mode uses the same asynchronous queue, tenant isolation, and report
retention as the ESG workbench. ESG keys cannot invoke AI modes, and AI keys
cannot invoke ESG commitment or recursive-freedom modes. Hosted
version-to-version comparison is not yet available.

## Version trace

The version-trace mode compares a previous and current document and reports:

- checks whose evidence grade improved or regressed;
- high-materiality regressions;
- newly introduced or resolved risk warnings;
- exact statement additions and removals;
- near-identical statements paired as modifications, with a similarity value.

The comparison uses written evidence only. It cannot determine why a change was
made, who approved it, or whether the revised control operated.

## Evidence-pack workflow

The local evidence workbench accepts a ZIP containing one manifest and its
policy, approval, rollback, monitoring, appeal and independent-review files.
It verifies SHA-256 pins, dates, issuers, file limits, ZIP path safety and
artifact/control compatibility before proposing an E2, E3 or E4 grade.

```powershell
ai-revisability-audit evidence-pack-seal evidence\manifest.yaml --output evidence\manifest.sealed.yaml
ai-revisability-audit evidence-pack evidence-pack.zip --format json --output evidence\report.json
```

Every E3/E4 proposal requires human confirmation. The workflow is documented in
[EVIDENCE_PACK_WORKFLOW.md](EVIDENCE_PACK_WORKFLOW.md). See the
[generated evidence-pack sample](AI_REVISABILITY_EVIDENCE_PACK_SAMPLE.md).

## Real-policy benchmark

The frozen 2026-11-23 benchmark covers 21 documents and 588 control decisions.
It includes the EU AI Act, the UK Data (Use and Access) Act 2025 and 2026 AI code
regulation, US federal actions, and enacted US state AI laws. Official
enactment summaries are explicitly marked and are not presented as full
statutory text.

The runnable dataset, source hashes, split assignment and claim boundary are in
[the benchmark directory](../benchmarks/ai_revisability_2026_11_23/README.md).
The generated machine-readable result is
[`validation/ai_revisability_benchmark_2026-11-23.json`](../validation/ai_revisability_benchmark_2026-11-23.json).

Frozen result: 588/588 exact control grades, 100% positive precision, 100%
positive recall, and 100% evidence coverage for predicted positives. This is a
single-reviewer written adjudication, not a blinded independent holdout.

## Review profiles

| Profile | Additional checks |
|---|---|
| `general` | Core alignment and governance controls |
| `news_media` | AI content provenance and editorial correction/retraction |
| `advertising` | Client disclosure and rights/consent evidence |
| `insurance` | Adverse-action explanation and human-review route |
| `industrial_design` | Design artifact provenance and design-freeze/rollback control |

Engineering-design review is intentionally deferred from the first release.

## Evidence grades

| Grade | Meaning |
|---|---|
| `absent` | The examined text did not support the control |
| `asserted` | A general claim or aspiration without a specific procedure |
| `documented` | A specific written control with supporting text |
| `operationally_evidenced` | A separate operating record demonstrates the control |
| `independently_verified` | An independent reviewer verified the evidence |
| `contradicted` | The text closes or conflicts with the control |
| `not_assessable` | The available material cannot support a conclusion |

The current document-only engine can generate `absent`, `asserted`,
`documented`, and `contradicted`. It does not automatically award
`operationally_evidenced` or `independently_verified`; those require additional
artifacts and human review.

## Core review dimensions

1. Alignment target and normative hierarchy
2. Revision authority and participation
3. Review cadence, revision triggers, and gradual change
4. Version identifier, change history, and prior-version access
5. Rollback conditions, authority, exercises, and protected clauses
6. Advance notice, explanation, appeal, refusal, and exit
7. Monitoring metrics, audit logs, and record retention
8. Independent oversight, anti-abuse controls, and uncertainty handling
9. Written capability-gate and interruption controls

## Report outputs

- JSON for machine processing
- Markdown for review and archival
- Standalone HTML for human reading
- Source spans, evidence requests, priority recommendations, warnings, and an
  explicit claim boundary

## Current limitation

This remains a rule-based product. The 2026-11-23 benchmark has a
calibration/evaluation split, but all documents were visible to the developer
while rules were refined. It is not an independent third-party holdout,
external methodological review, or organization-level operational-evidence
test.

Hosted evidence-pack intake is implemented. Customer-confirmed operational
promotion and a persistent cross-organisation source-change registry are not yet
deployed.
