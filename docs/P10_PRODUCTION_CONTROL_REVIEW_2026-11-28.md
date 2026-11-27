# P10 Production Control Review

Date: 2026-11-28

Status: PASS

## Production identities

| Component | Current identity |
|---|---|
| API Worker | `esg-commitment-audit-api` |
| API Worker version | `46a5bae8-12c3-4b18-908e-d8d97abbabc9` |
| MCP Worker | `esg-commitment-audit-mcp` |
| Container application | unchanged |
| D1 database | unchanged |
| Gumroad offers | unchanged |

## Public smoke test

The following routes returned HTTP 200 from production:

- `/`
- `/ai-revisability-audit`
- `/esg-commitment-audit`
- `/cre-os`
- `/ds-eos`
- `/fcp-stack`
- `/v1/health`
- `/v1/offers`

`/recursive-freedom` and `/recursive-freedom/sample` returned HTTP 308 to the
canonical AI-audit pages.

Production browser checks at 1440x900 and 390x844 found no page-level horizontal
overflow and no interactive button below 44 pixels. Production screenshots and
local route screenshots are stored under
`validation/screenshots/portfolio-1.0.1/`.

## Monitoring

Existing Cloudflare observability, the fifteen-minute GitHub production-health
workflow and the support route `members@ics-studies.org` remain active.

## Rollback

The rollback target and command are recorded in
`docs/P8_ROLLBACK_ADDENDUM_2026-11-28.md`.

## Claim boundary

The deployment establishes that the five public product pages and links are
available. It does not establish independent scientific validation, legal
compliance, audit assurance or market validation.
