# v0.6.4 release check

Date: 2026-11-28 (Asia/Shanghai)

Status: fully published and validated.

## Versions and artifacts

| Item | Verified value |
|---|---|
| Python package | `0.6.4` |
| Codex plugins | `0.6.4` |
| AI methodology | `RFP-AI-revisability-document-v0.3.0` |
| Worker health version | `0.6.4` |
| API Worker version | `20535272-a171-4065-990c-aceb7afa30c4` |
| MCP Worker version | `4cefeee5-50b0-44ea-9e85-ed4d4085c7ff` |
| Container image | `0.6.4-release-2026-11-28` |
| Container digest | `sha256:863bc83f4db4ef7ad8ae16e69a970cda756ae2b599d0be87fd515434b620da42` |
| AI plugin SHA-256 | `7d84dc385c199451f1cd12276bcda282de042facd1f87b9eddc336ac3b011641` |
| ESG plugin SHA-256 | `2bd78ee01b8aa9e311851fc5743432621e7e61dca14583c7ca565c5b28128d05` |
| Container wheel SHA-256 | `3f5f91ace1503df1446e693d2caea670db05c4c33e468c849e641acf98c92e5f` |
| AI English manual SHA-256 | `bce2ecae3af227069c5ee54810f9f89a84063c589884e9d4ef2915af34bbbbd9` |
| ESG English manual SHA-256 | `5dbfb1cf864e6ce2d13fbc581bb1dbd9fab166c05a679ed654d82dd8f4b67a38` |

## Automated checks

| Check | Result |
|---|---|
| Python regression suite | 322 passed |
| Plugin and bundle tests | 14 passed |
| Ruff lint and format | passed |
| TypeScript and Wrangler types | passed |
| Main Worker dry run | passed |
| Remote MCP Worker dry run | passed |
| AI external multi-format gate | passed |

## External AI gate

The frozen gate contains 112 decisions covering NIST AI RMF 1.0, a formal
policy, Meta Llama 3.2 and the held-out Mistral 7B Instruct v0.3 model card.

| Metric | Result |
|---|---:|
| Exact-grade accuracy | 100% |
| Positive precision | 100% |
| Positive recall | 100% |
| Evidence coverage | 100% |
| Evaluation-split exact accuracy | 100% |
| Mismatches | 0 |

## Container and production checks

- The pushed container classified the Meta model card as `model_card`.
- The container returned all five expected positives under the `v0.3.0`
  methodology.
- `/v1/health` returned version `0.6.4`.
- `/`, the workbench, activation routes and all five product pages returned
  HTTP `200`.
- `/v1/offers` retained both products, prices, quotas, monthly interval and
  founding limits.
- Remote MCP `/mcp/ai` initialization returned version `0.6.4`.
- A real hosted Meta model-card job completed with the expected result and was
  deleted. The temporary organisation was deactivated and its key file removed.

## Publication checks

| Destination | Verified result |
|---|---|
| AI GitHub Release | `v0.6.4+build.1`, plugin ZIP and refreshed English manual |
| ESG GitHub Release | `v0.6.4+build.1`, plugin ZIP and refreshed English manual |
| Portfolio GitHub Release | `portfolio-v1.0.3` |
| AI Gumroad page | HTTP `200`; displays `VERSION 0.6.4` |
| ESG Gumroad page | HTTP `200`; displays `VERSION 0.6.4` |
| GitHub production health | passed after publication |
| Isolated Codex cold install | AI and ESG installed, listed and removed independently at `0.6.4` |

The initially published `v0.6.4` release tags were preserved. Because their
manual assets were stale, the refreshed manuals and unchanged plugin artifacts
were published as `v0.6.4+build.1` under SemVer build-metadata rules.

## Compatibility and rollback

- The report schema remains `0.6.0`; document-type and evidence-role fields are
  additive.
- ESG rules, prices, quotas, seats and refund terms are unchanged.
- Previous API Worker `b60a8185-cbfd-4eeb-862c-b0e3a2dcc348`, MCP Worker
  `53da401a-4e1b-4faa-b1c1-ae9934164e69` and container
  `0.6.3-release-2026-11-28` remain the rollback path.

## Release boundary

The external gate verifies deterministic classification against frozen written
documents. It does not establish independent validation, legal compliance,
assurance, model safety or operational control effectiveness.
