# v0.6.5 release check

Date: 2026-11-29 (Asia/Shanghai)

Status: fully published and validated.

## Versions and artifacts

| Item | Verified value |
|---|---|
| Python package | `0.6.5` |
| AI and ESG plugins | `0.6.5` |
| Production API | `0.6.5` |
| API Worker version | `0cd77a88-5588-40d4-a35e-a5c10261ed82` |
| Remote MCP Worker version | `bd5d855a-6440-4e36-9017-8084873fffb4` |
| Container application ID | `a0388c88-a4cc-4e89-ab32-cf90acad3dcb` |
| Container image | `esg-commitment-audit-api-auditcontainer:0.6.5-release-2026-11-29` |
| Container digest | `sha256:97c9dc20f10cb9210ce1c0711089b4aadc9182f18b1116e750512cfbaf6b9f23` |
| AI plugin SHA-256 | `55021e8d6830757c807298e80d18e31e937dc5cb0a9230a94aef519abdd7a1d2` |
| ESG plugin SHA-256 | `20ff72c5751a6dd18b20fdcb6191dfce1c425b157c74d3ffb8ad1ec5eb20284e` |

## Automated checks

| Check | Result |
|---|---|
| Python regression suite | 406 passed |
| Plugin and bundle tests | 15 passed |
| Ruff lint and format | passed |
| TypeScript `tsc --noEmit` | passed |

## Extraction quality

The frozen five-report gate retains 35 unique candidates at 100% positive
precision and 0% duplicate rate. It covers Microsoft, Google 2023, Google 2025,
Apple Environmental Progress 2025 and Apple CDP 2025.

The final unseen Vornado 2020 SEC-filed HTML report has two unique candidates,
both valid, giving 100% positive precision and 0% duplicate rate. Earlier
failed holdouts were moved into development calibration and are not reported as
unseen validation.

Version 0.6.5 specifically adds report-suite section responsibility inference,
cross-document reference filtering, direct HTML ingestion, reconstructed
target/progress tables and stable cross-section deduplication.

## Production checks

- `/v1/health` returned `0.6.5` with status `ok`.
- Remote `/mcp/ai` and `/mcp/esg` initialize handshakes returned protocol
  `2025-06-18` and server version `0.6.5`.
- `/mcp/ai` exposed seven tools; `/mcp/esg` exposed six tools.
- A real SEC HTML report completed through the hosted API.
- The live job returned two commitments, both in the `moderate` structure band.
- The temporary organisation's quota moved from `0` to `1`, and the
  organisation was deactivated immediately after verification.
- The four healthy container instances and the v0.6.5 image are registered in
  the correct Cloudflare account.

## Publication checks

| Destination | Verified result |
|---|---|
| Portfolio GitHub Release | `portfolio-v1.0.4`, published |
| AI GitHub Release | `v0.6.5`, plugin ZIP uploaded with the expected SHA-256 |
| ESG GitHub Release | `v0.6.5`, plugin ZIP uploaded with the expected SHA-256 |
| AI Gumroad page | `VERSION 0.6.5` visible; US$99/month and refund terms unchanged |
| ESG Gumroad page | `VERSION 0.6.5` visible; US$29/month and refund terms unchanged |
| GitHub pull requests | Portfolio #5, AI #1 and ESG #1 merged |

The GitHub, Cloudflare and Gumroad releases were verified after publication.

## Compatibility and rollback

- The report schema remains `0.6.0`.
- Prices, quotas, founding-seat limits and refund terms are unchanged.
- Previous API Worker `20535272-a171-4065-990c-aceb7afa30c4`, remote MCP Worker
  `4cefeee5-50b0-44ea-9e85-ed4d4085c7ff` and container
  `0.6.4-release-2026-11-28` remain the rollback path.

## Release boundary

The release validates deterministic extraction against the named frozen
samples. It is a document audit, not assurance, legal advice, a greenwashing
verdict or evidence that an organisation's controls are operationally
effective.
