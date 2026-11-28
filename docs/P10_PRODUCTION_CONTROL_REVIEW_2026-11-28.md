# P10 Production Control Review

Date: 2026-11-28

Status: PASS

## Production identities

| Component | Current identity |
|---|---|
| API Worker | `esg-commitment-audit-api` |
| API Worker version | `20535272-a171-4065-990c-aceb7afa30c4` |
| MCP Worker | `esg-commitment-audit-mcp` |
| MCP Worker version | `4cefeee5-50b0-44ea-9e85-ed4d4085c7ff` |
| Container application | `esg-commitment-audit-api-auditcontainer` |
| Container image | `0.6.4-release-2026-11-28` |
| D1 database | unchanged |
| Gumroad prices, quotas, seats and refund terms | unchanged |

## Public smoke test

The following routes returned HTTP 200 from production:

- `/`
- `/workspace`
- `/activate`
- `/ai-revisability-audit/activate`
- `/ai-revisability-audit`
- `/esg-commitment-audit`
- `/cre-os`
- `/ds-eos`
- `/fcp-stack`
- `/v1/health`
- `/v1/offers`

`/recursive-freedom` and `/recursive-freedom/sample` returned HTTP 308 to the
canonical AI-audit pages.

The remote MCP `/mcp/ai` initialize handshake returned HTTP 200 and version
`0.6.4`. A local instance of the production container classified the Meta Llama
3.2 card as a model card and returned the five expected positive findings under
methodology `RFP-AI-revisability-document-v0.3.0`. A real hosted production job
then returned the same result; the job and temporary account were removed.

Production browser checks at 1440x900 and 390x844 found no page-level horizontal
overflow and no interactive button below 44 pixels. Production screenshots and
local route screenshots are stored under
`validation/screenshots/portfolio-1.0.1/`.

## Monitoring

Cloudflare observability remains enabled. The fifteen-minute GitHub
production-health workflow checks health, both activation routes, the
workbench, all five product pages, the five landing-page product links and both
legacy redirects. The support route `members@ics-studies.org` remains active.

## Rollback

The rollback target and command are recorded in
`docs/P8_ROLLBACK_ADDENDUM_2026-11-28.md`.

## Claim boundary

The deployment establishes that the five public product pages and links are
available. It does not establish independent scientific validation, legal
compliance, audit assurance or market validation.
