# AI Alignment Revisability Audit

![AI Alignment Revisability Audit](assets/cover.png)

One AI-governance product for reviewing whether AI policies, constitutions,
model cards and governance frameworks define who can change the rules, how
changes are detected and challenged, and whether supplier exit, rollback and
multi-agent authority can be evidenced.

**Product type:** hosted audit service and Codex/Claude MCP plugin.

## Connected modes

- **Review:** 28 core written controls; 38 when the MIT-Arbiter
  `multi_agent` scope is selected.
- **Monitor:** deterministic comparison of approved policy, model-card,
  contract or regulatory snapshots, with affected-control mapping.
- **Exit Assurance:** 22 written and operating-evidence controls for a single
  system; 30 in the multi-agent scope.
- General, news-media, advertising, insurance and industrial-design profiles.
- Governance scopes for single systems, vendor portfolios and multi-agent
  systems.
- Evidence grades from absent through independently verified.
- Sealed evidence-pack review with human-confirmed E2/E3/E4 proposals.
- Product-specific API-key checks before upload.

## Approved plan ladder

| Plan | Monthly price | Included capabilities |
|---|---:|---|
| Founding Review | US$99 | Review, 100 jobs, first 20 organizations |
| Professional | US$249 | Review + Monitor |
| Assurance | US$499 | Review + Monitor + Exit Assurance |
| Enterprise | From US$1,500 | Connectors, private deployment, retention and support |

The Founding Review plan is the current published checkout. The additional
plans remain candidates until the external release freeze is lifted and their
checkout entitlements are verified.

The AI plugin also includes a free local structured MIT-Arbiter module for
authority/delegation graphs, collaboration protocols, handoff integrity,
responsibility chains, control events, collusion-risk signals, deterministic
pressure tests and import-only MCP/A2A profiles.
The v1 validation normalizes 21 public MCP, A2A and multi-agent framework
records without treating documentation as operating evidence.

- [Gumroad](https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit)
- [Activate](https://esg-commitment-audit-api.franka328162810.workers.dev/ai-revisability-audit/activate)
- [Product page](https://esg-commitment-audit-api.franka328162810.workers.dev/ai-revisability-audit)
- [Full documentation](../../docs/AI_ALIGNMENT_REVISABILITY_AUDIT.md)

## Install

```powershell
codex plugin marketplace add ics-studies/ai-alignment-revisability-audit --ref main
codex plugin add ai-alignment-revisability-audit@ics-studies-ai-audit
$env:ICS_AUDIT_API_KEY = "<AI API key>"
```

The AI plugin package includes `runtime/esg_commitment_audit-0.7.0-py3-none-any.whl`
for the four local MIT-Arbiter tools. Install that wheel into the Python
environment used by the plugin, then point `ICS_PYTHON_BIN` to its interpreter:

```powershell
python -m pip install "<installed-plugin>/runtime/esg_commitment_audit-0.7.0-py3-none-any.whl"
$env:ICS_PYTHON_BIN = (Get-Command python).Source
```

This plugin is not an ESG audit add-on. It requires an `ai_live_` key from the AI
product and rejects an ESG key before uploading a document.

Review, Monitor and Exit Assurance share one organization workspace. MIT-Arbiter
is a horizontal governance module inside those modes, not a fourth mode or a
separately charged SKU. The product does not certify model safety, legal
compliance, supplier exit or successful rollback.
