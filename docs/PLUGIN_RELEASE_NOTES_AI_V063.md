# AI Alignment Revisability Audit v0.6.3

Version `0.6.3` keeps the AI Alignment Revisability Audit plugin on the same
tested MCP/API runtime revision as the hosted audit service.

## What changed

- The independently installable AI plugin is aligned to hosted version
  `0.6.3`.
- The shared MCP core retains the verified AI policy, version-comparison and
  evidence-pack workflows.
- The 28 general written controls, five industry profiles and 30-control
  profile reviews are unchanged.
- The JSON report schema remains `0.6.0`.
- Commercial price, quota, seats and refund terms are unchanged.

## Install

```powershell
codex plugin marketplace add ics-studies/ai-alignment-revisability-audit --ref main
codex plugin add ai-alignment-revisability-audit@ics-studies-ai-audit
$env:ICS_AUDIT_API_KEY = "<AI API key>"
```

## Release artifact

`ai-alignment-revisability-audit-0.6.3-plugin.zip`

SHA-256:
`381b9642bc905dc0f97702e85dcab1bffe8fefa6ad50c1680f768b96afac87b4`

## Product boundary

The audit reviews written governance and submitted operating evidence. It does
not certify AI safety, alignment, legal compliance, actual control operation or
the truth of an organisation's claims.
