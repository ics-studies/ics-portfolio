# AI Alignment Revisability Audit

Local implementation candidate: `0.7.0`

Live hosted release: `0.6.5`. The 0.7.0 candidate is not deployed while the
external release freeze remains active. It uses the upgraded shared document
runtime `RFP-AI-revisability-document-v0.3.0`, adding document-kind awareness,
section-aware evidence roles and stronger separation between general assertions
and specific written controls. The candidate Review report schema is `0.7.0`
because it adds an additive governance-scope field.

The product has three connected modes: **Review**, **Monitor** and **Exit
Assurance**. An optional `multi_agent` scope activates the MIT-Arbiter
governance module. It is not a fourth mode or a separately charged product.

MIT-Arbiter is a shared governance module, not a separate product or AI Audit
mode. The product context is **AI alignment, oversight and exit assurance**. It
evaluates governance records and does not prove intent or operational safety.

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
ai-revisability-audit audit examples\revisability_strong_policy.md --scope multi_agent
ai-revisability-audit audit examples\revisability_strong_policy.md --format html --output audit-output\revisability.html
ai-revisability-audit compare examples\revisability_policy_v1.md examples\revisability_policy_v2.md
ai-revisability-audit evidence-pack-seal examples\evidence-pack\manifest.yaml --output examples\evidence-pack\manifest.sealed.yaml
ai-revisability-audit evidence-pack examples\evidence-pack\manifest.sealed.yaml --format html --output audit-output\evidence-pack.html
ai-revisability-audit monitor compare examples\revisability_policy_v1.md examples\revisability_policy_v2.md --scope multi_agent
ai-revisability-audit monitor run --config monitor.yaml --state .monitor-state
ai-revisability-audit exit-manifest-seal exit-audit\exit-manifest.yaml
ai-revisability-audit exit-assurance exit-audit\exit-manifest.sealed.yaml --format html
ai-revisability-audit benchmark benchmarks\ai_revisability_external_2026_11_28\dataset.yaml --sources benchmarks\ai_revisability_external_2026_11_28 --strict
ai-revisability-audit serve
```

Open the local workbench at:

```text
http://127.0.0.1:8765/revisability
http://127.0.0.1:8765/revisability/versions
http://127.0.0.1:8765/revisability/evidence
http://127.0.0.1:8765/revisability/monitor
http://127.0.0.1:8765/revisability/exit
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

The first 20 organizations retain the Founding Review subscription at
US$99/month with the original 100-job allowance. The approved but not yet
published ladder is Professional at US$249/month for Review and Monitor,
Assurance at US$499/month for all modes and multi-agent operating evidence, and
Enterprise from US$1,500/month for connectors and private deployment.

Policy documents are limited to 100 pages and 50 MB. Evidence and exit ZIPs are
limited to 100 MB compressed and 200 MB uncompressed. Monitor requests are
limited to two 10 MB snapshots in a 30 MB request. Reports remain available for
seven days.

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

## External multi-format gate

Version 0.6.4 adds a frozen 112-decision gate covering:

- NIST AI Risk Management Framework 1.0;
- a formal policy fixture with all 28 controls;
- the Meta Llama 3.2 model card; and
- the held-out Mistral 7B Instruct v0.3 model card.

The gate requires at least 90% exact-grade accuracy, 90% positive precision,
85% positive recall and complete evidence coverage in both the combined and
held-out evaluation results. The current result is 100% on every gate metric.
See the [external validation summary](EXTERNAL_AI_VALIDATION_V064.md).

The report now records `document_kind`; each evidence span records
`evidence_role`, `match_score` and `match_reason`.

## Historical real-policy benchmark

The frozen 2026-11-23 benchmark covers 21 documents and 588 control decisions.
It includes the EU AI Act, the UK Data (Use and Access) Act 2025 and 2026 AI code
regulation, US federal actions, and enacted US state AI laws. Official
enactment summaries are explicitly marked and are not presented as full
statutory text.

The runnable dataset, source hashes, split assignment and claim boundary are in
[the benchmark directory](../benchmarks/ai_revisability_2026_11_23/README.md).
The generated machine-readable result is
[`validation/ai_revisability_benchmark_2026-11-23.json`](../validation/ai_revisability_benchmark_2026-11-23.json).

Its frozen result was 588/588 exact control grades under methodology
`v0.2`. It remains a historical calibration record and is not the current
0.6.4 release gate.

## Review profiles

| Profile | Additional checks |
|---|---|
| `general` | Core alignment and governance controls |
| `news_media` | AI content provenance and editorial correction/retraction |
| `advertising` | Client disclosure and rights/consent evidence |
| `insurance` | Adverse-action explanation and human-review route |
| `industrial_design` | Design artifact provenance and design-freeze/rollback control |

Engineering-design review is intentionally deferred from the first release.

## Governance scopes

| Scope | Meaning |
|---|---|
| `single_system` | One model, agent or bounded AI system |
| `vendor_portfolio` | A portfolio of suppliers, models or services |
| `multi_agent` | A multi-agent system using the MIT-Arbiter module |

The `multi_agent` scope adds a separate Review dimension with ten written
controls: agent inventory, goals, authority graph, conflict protocol, human
approval, escalation and dissent, responsibility, tool permissions, third-party
effects, and shutdown/takeover/rollback.

The structured MIT-Arbiter extension adds five machine-checkable record
families: authority graph, collaboration protocol registry, handoff envelope,
responsibility chain and control event. Local Review can combine the written
multi-agent scope with a `--mit-arbiter-bundle`. The same records support
Monitor comparison and Exit Assurance operating artifacts. See
[MIT_ARBITER_GOVERNANCE.md](MIT_ARBITER_GOVERNANCE.md).

The v1 public-source validation normalizes 21 MCP, A2A and multi-agent framework
documents, verifies every captured source hash and keeps public documentation
separate from operating evidence. No public document was promoted into a dated
handoff, responsibility decision or control event. See
[MIT_ARBITER_REAL_WORLD_VALIDATION_v1.md](MIT_ARBITER_REAL_WORLD_VALIDATION_v1.md).

## Monitor

Monitor compares two approved snapshots and maps changes to Review controls.
Categories cover material-change notice, unilateral modification, model
version, capability limits, data use, subprocessors, incidents, appeal/exit,
shutdown/rollback, pricing/continuity, audit rights and multi-agent authority,
tool, approval and takeover changes.

Public URL collection is limited to HTTPS, rejects private or loopback
addresses, validates redirects and caps each snapshot at 10 MB.

## Exit Assurance

Exit Assurance uses a sealed ZIP containing an `exit-manifest.yaml`, written
documents and optional operating artifacts. The single-system scope has 22
controls. The multi-agent scope adds eight controls for agent dependency maps,
authority graphs, human takeover, per-agent shutdown, credential revocation,
trace export, graph rollback and delegated third-party effects.

The output is a control-level evidence profile. It does not produce a single
exit score and does not guarantee that a supplier will cooperate.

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

This remains a rule-based product. The 0.6.4 external gate contains a held-out
model card, but the developer exposed the NIST, Meta and formal-policy examples
while refining the rules. The gate prevents known regressions; it is not an
independent third-party methodological review or an organization-level
operational-evidence test.

Hosted Review, Monitor and Exit request jobs are implemented locally and in the
unreleased Worker/container code. They are not deployed. A persistent hosted
source-change registry, customer-confirmed operational promotion and external
client lifecycle trial remain release gates.
