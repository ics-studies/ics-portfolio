# ESG Commitment Audit v0.6.4

Version `0.6.4` is a coordinated shared-runtime release. The ESG extraction
rules introduced in `0.6.3` are unchanged, including:

- layout-aware PDF table reconstruction;
- commitment-level page evidence;
- scope-aware deduplication;
- target-year recovery; and
- historical and boilerplate filtering.

The methodology remains `CRV-ESG-structure-v0.2`; the rule pack remains
`0.3.0`.

## Install

```powershell
codex plugin marketplace add ics-studies/esg-commitment-audit --ref main
codex plugin add esg-commitment-audit@ics-studies-esg-audit
$env:ICS_AUDIT_API_KEY = "<ESG API key>"
```

## Compatibility

The report schema, prices, quotas, seats, refund terms and evidence rules are
unchanged. This release aligns the independently installed ESG plugin with the
shared MCP/API version used by the AI product.
