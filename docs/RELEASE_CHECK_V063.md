# v0.6.3 release check

Date: 2026-11-28 (Asia/Shanghai)

Status: production deployed and validated.

## Versions and artifacts

| Item | Verified value |
|---|---|
| Python package | `0.6.3` |
| Codex plugins | `0.6.3` |
| Worker health version | `0.6.3` |
| API Worker version | `b60a8185-cbfd-4eeb-862c-b0e3a2dcc348` |
| MCP Worker version | `53da401a-4e1b-4faa-b1c1-ae9934164e69` |
| Container image | `0.6.3-release-2026-11-28` |
| Container digest | `sha256:129dbc83c65b3bb22d3e2b6c54be473f032abfc0c939d8dc9897bea82cbd187d` |
| AI plugin SHA-256 | `381b9642bc905dc0f97702e85dcab1bffe8fefa6ad50c1680f768b96afac87b4` |
| ESG plugin SHA-256 | `bdbafc3bb5b84da06e63902b0731205e7e3f15e73c01d407cc91eb8c24f641a0` |
| Container wheel SHA-256 | `9b43030a40588b066a6e14ba3805702829def9455b4152c1ab9ec86b816179cb` |

## Automated checks

| Check | Result |
|---|---|
| Python regression suite | 318 passed |
| Plugin and bundle tests | 14 passed |
| Ruff lint and format | passed |
| TypeScript and Wrangler types | passed |
| Main Worker dry run | passed |
| Remote MCP Worker dry run | passed |
| External commitment quality gate | passed |

The external quality gate covered two public reports:

| Sample | Candidates | Precision | Target recall | Duplicates | False positives | Boilerplate evidence |
|---|---:|---:|---:|---:|---:|---:|
| Microsoft 2026 | 12 | 100% | 100% | 0 | 0 | 0 |
| Google 2022 holdout | 21 | 100% | 100% | 0 | 0 | 0 |

## Container verification

The pushed production image was run locally on a non-production port. A real
Microsoft 2026 report upload returned:

- HTTP `200`;
- 12 extracted commitments;
- methodology `CRV-ESG-structure-v0.2`;
- six machine-readable rotated-text warnings; and
- no audit request failure.

## Production checks

- `/v1/health` returned version `0.6.3`.
- `/v1/offers` retained both published products, prices, 100-job limits,
  monthly interval and 20-organisation founding caps.
- `/`, `/workspace`, both activation routes and all five product pages returned
  HTTP `200`.
- Remote MCP `/mcp/ai` initialization returned HTTP `200` and version `0.6.3`.
- Cloudflare observability remains enabled.

## Publication checks

| Destination | Verified result |
|---|---|
| AI GitHub Release | `https://github.com/ics-studies/ai-alignment-revisability-audit/releases/tag/v0.6.3` |
| ESG GitHub Release | `https://github.com/ics-studies/esg-commitment-audit/releases/tag/v0.6.3` |
| Portfolio GitHub Release | `https://github.com/ics-studies/ics-portfolio/releases/tag/portfolio-v1.0.2` |
| AI Gumroad page | HTTP `200`; displays `VERSION 0.6.3` |
| ESG Gumroad page | HTTP `200`; displays `VERSION 0.6.3` and `CRV-ESG-structure-v0.2` |
| GitHub production health | passed after the portfolio push |
| GitHub Release asset checksums | both plugin ZIPs match the approved SHA-256 values |
| Isolated Codex cold install | AI and ESG plugins installed, listed and removed independently at `0.6.3` |
| Hosted audit execution | temporary trial organisation completed one job, deleted it and was deactivated |

Both GitHub product releases contain the independently named plugin ZIP and
English manual. The public portfolio build contains the Claude Code, Hermes,
WorkBuddy and generic MCP adapter templates and passes all 14 public plugin
tests.

## Compatibility and rollback

- The JSON report schema remains `0.6.0`.
- AI policy controls remain 28 general and 30 profile-specific checks.
- Gumroad prices, quotas, seats and refund terms are unchanged.
- The previous API Worker version `a40964be-d142-4732-b898-2ee669c05d89` and
  container `0.6.2-release-2026-11-27` remain the rollback path.

## Release boundary

This release verifies the extraction repair, packaging and production rollout.
It does not convert the product into assurance, legal compliance, greenwashing
determination or a certification of underlying sustainability performance.
