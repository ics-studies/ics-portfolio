# ESG Commitment Audit

![ESG Commitment Audit](assets/cover.png)

An independent Codex plugin for extracting sustainability and climate
commitments from long reports, tracing each finding to source evidence, and
testing observability, enforceability and revisability.

**Product type:** hosted audit service and Codex/Claude MCP plugin.

## Included

- Chinese and English commitment extraction.
- Page- or paragraph-level evidence.
- ICS CRV dimension checks and configurable weighting presets.
- Explicit missing evidence rather than filled-in assumptions.
- Product-specific API-key checks before upload.
- Four local-only MIT-Arbiter governance record tools.

## Hosted offer

US$29/month for 100 audited documents, one organization, one shared API key and
the first 20 customer organizations.

- [Gumroad](https://icsstudies.gumroad.com/l/esg-commitment-audit)
- [Activate](https://esg-commitment-audit-api.franka328162810.workers.dev/activate)
- [Customer guide](../../docs/PRODUCT_GUIDE.md)
- [Methodology](../../docs/METHODOLOGY.md)

## Install

```powershell
codex plugin marketplace add ics-studies/esg-commitment-audit --ref main
codex plugin add esg-commitment-audit@ics-studies-esg-audit
$env:ICS_AUDIT_API_KEY = "<ESG API key>"
```

This plugin is not an AI-governance add-on. It requires an `esg_live_` key from
the ESG product and rejects an AI key before uploading a document.

## Local MIT-Arbiter tools

The plugin exposes `assess_mit_arbiter_bundle`,
`compare_mit_arbiter_bundles`, `run_mit_arbiter_pressure_tests` and
`get_mit_arbiter_capabilities` from the plugin menu. These tools run locally,
make no network request and do not connect to MCP or A2A endpoints.

The matching `runtime/esg_commitment_audit-0.7.0-py3-none-any.whl` is included
in the plugin archive. Install it into a local Python environment and set
`ICS_PYTHON_BIN` to that interpreter. From source, set
`ICS_MIT_ARBITER_PYTHONPATH` to the repository `src` directory.

The tools review authority, protocol, handoff, responsibility and control
records. They do not prove intent, operational safety or sustainability
performance.
