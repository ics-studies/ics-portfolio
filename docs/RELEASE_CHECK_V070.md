# ICS Portfolio 0.7.0 Release Check

Date: 2026-12-04 (Asia/Shanghai)

Status: **PRODUCTION RELEASE PASS**

Source base: `e6b91cc` plus this release record.

This record covers the authorized five-product production release. Public
manuals are English-only; source-language test excerpts may be retained where
required for methodological fidelity.

## Product scope

MIT-Arbiter is one shared governance module, not a separate product, checkout
item, API-key family or fourth AI Audit mode.

| Product | Version | Product context | API-key family |
|---|---:|---|---|
| AI Alignment Revisability Audit | 0.7.0 | AI alignment, oversight and exit assurance | `ai_live_` |
| ESG Commitment Audit | 0.7.0 | ESG evidence collection and assurance preparation | `esg_live_` |
| CRE-OS | 1.1.0 | Shared governance-record reference platform | none |
| DS-EOS | 0.3.0 | Decision support under deep uncertainty | none |
| FCP-Stack | 0.2.0 | First-contact signal review and response coordination | none |

The AI and ESG plugins expose the same four local read-only MCP tools. All five
product CLIs expose `mit-arbiter assess`, `compare`, `pressure-test` and `seal`.

## Automated verification

| Check | Result | Evidence |
|---|---:|---|
| Full Python suite | passed | `pytest -q`; one upstream Starlette/httpx deprecation warning |
| MIT-Arbiter focused suite | passed | Core, migration, adapters, CLI, Monitor, Pressure, real-source, conformance |
| Node MCP and bundle suite | 20 passed | `plugins/core/*.test.mjs` |
| Ruff lint | passed | `ruff check src tests validation scripts cloudflare/scripts` |
| TypeScript | passed | `tsc --noEmit -p cloudflare` |
| All-product validator | passed | 5/5 products; Pressure 18/18 |
| Real-scenario local matrix | passed | 28/28 product and shared workflows |
| Credible real samples | passed | 25/25; five per product |
| Independent sample review | approved | 0 Critical, 0 Important |
| Author authorization | approved | Standing conditional authorization |
| Staging and rollback | passed | Dry-runs, restore drill, rollback targets and health baseline |

The Python warning is an upstream compatibility notice. No test failed.

## Cross-product conformance

The canonical example bundle produced the same bundle SHA-256 and the same
control key, grade and rationale through every adapter:

- bundle SHA-256:
  `03a1dfc990edd1661b9b338cc0aadc6c204f80b1a3e65609a942e6294ee83032`;
- control-signature SHA-256:
  `5c2bbd25a42f847c136badb524f19d710e215244f1c3f53af74fff6e311ce975`;
- evidence-signature SHA-256:
  `158af80c8c82e928c14506a3025caebf72699792b64fd7eb15771724ca31a765`;
- assessment checks per product: 36;
- Monitor changes for identical input: 0;
- Pressure scenarios per product: 18/18;
- adapter exposure of another product's API-key family: 0.

The validator invokes each product's actual CLI entry point for assess, compare
and pressure-test before writing its record.

See
[MIT_ARBITER_ALL_PRODUCTS_VALIDATION.md](MIT_ARBITER_ALL_PRODUCTS_VALIDATION.md)
and the machine-readable record
[mit_arbiter_all_products_v1.json](../validation/mit_arbiter_all_products_v1.json).

## Real-scenario acceptance

The shared matrix executed 28 local workflows across the five products and all
five CLI entry points. It covered public AI sources, ESG report/non-report
behavior, CRE-OS package/status/metric behavior, DS-EOS mission and irreversible
decision scenarios, and FCP-Stack signal/coordination scenarios.

The run found and corrected:

1. a Windows GBK console crash in AI Review JSON output;
2. a DS-EOS missing-input traceback;
3. an FCP-Stack missing-input traceback.

The revised acceptance rule requires at least five credible real samples per
product, standards-based testing, independent cross-validation and the author's
standing conditional authorization. Current real-sample evidence is **25/25**.

See [REAL_SCENARIO_ACCEPTANCE_V1.md](REAL_SCENARIO_ACCEPTANCE_V1.md) and
[real_scenario_acceptance_v1.json](../validation/real_scenario_acceptance_v1.json).

## Reproducible packages

Two independent local release builds were made:

- `dist-independent-2026-12-04-release-final`;
- `dist-independent-2026-12-04-release-final2`.

All six artifact hashes matched.

| Artifact | Version | SHA-256 |
|---|---:|---|
| `ics_cre_os-1.1.0-py3-none-any.whl` | 1.1.0 | `b3325b583e318b1f77270f287314e0fbff79ece98c382ce0e2eea2586beb4f15` |
| `ics_ds_eos-0.3.0-py3-none-any.whl` | 0.3.0 | `ab347d48d28960847c2e94681adf7d1d3f63f06cb548679a6e0006c6d0ad4142` |
| `ics_fcp_stack-0.2.0-py3-none-any.whl` | 0.2.0 | `191657254f0642ac1a46178c9e70c0145ba0359bd958e5ed0697cdbcf4a46db7` |
| `esg_commitment_audit-0.7.0-py3-none-any.whl` | 0.7.0 | `898e9e0ee6bc2a3094bca317d802a49b3a541c4405d38d0302762977e0813011` |
| `ai-alignment-revisability-audit-0.7.0-plugin.zip` | 0.7.0 | `43ee67e1cc538136ab8909413330fe6d8e9ba0f0b60f375677c36f9a11d5889b` |
| `esg-commitment-audit-0.7.0-plugin.zip` | 0.7.0 | `afcc46e8a6bea3282f257ac0db43381bcdbeb352a7eeeeca5dd9e2c7520ef3e7` |

Both plugin ZIPs include the matching shared runtime wheel under `runtime/`.
The isolated wheel smoke imported the built CRE-OS, DS-EOS, FCP-Stack and both
plugin product entry points and executed a MIT-Arbiter assessment through each.

The build environment staged only the declared Pydantic and PyYAML dependencies,
asserted that all three installed package origins resolved inside the smoke
venv, and verified the required MIT-Arbiter modules inside the CRE-OS wheel. The
CRE-OS wheel declares both dependencies for normal user installation.

## Production deployment

| Component | Release identity |
|---|---|
| API Worker | `5cc34134-5621-4aba-8645-a8f553827bba` |
| Remote MCP Worker | `906bdaf5-2e4d-43be-904c-ae3789c59f25` |
| Container application | `a0388c88-a4cc-4e89-ab32-cf90acad3dcb` |
| Container image | `0.7.0-release-2026-12-04-final` |
| Registry digest | `sha256:caf6787633a7001c78a6371b361e910dcebf9532ff81d8c17e333db3c07e47c6` |
| Previous API rollback version | `df59cae3-b58c-4b80-8ac4-852fd34eb6dc` |
| Previous MCP rollback version | `9782f2c6-af91-4d4a-a31a-dd340cf1ffd4` |

The pre-release D1 export had SHA-256
`c582ff3b3be36f45c8d19ab9a783f026b3ed161749318861815beb676e110ae4`
and restored with integrity `ok`. Migration `0007_governance_scope.sql` then
applied successfully. API health and public product pages returned HTTP 200;
the remote MCP initialization response reported version `0.7.0`.

## Publication verification

The public GitHub releases were created from the verified main-branch commits:

- AI Alignment Revisability Audit:
  `https://github.com/ics-studies/ai-alignment-revisability-audit/releases/tag/v0.7.0`
- ESG Commitment Audit:
  `https://github.com/ics-studies/esg-commitment-audit/releases/tag/v0.7.0`
- CRE-OS:
  `https://github.com/ics-studies/cre-os/releases/tag/v1.1.0`
- DS-EOS:
  `https://github.com/ics-studies/ds-eos/releases/tag/v0.3.0`
- FCP-Stack:
  `https://github.com/ics-studies/fcp-stack/releases/tag/v0.2.0`
- Portfolio:
  `https://github.com/ics-studies/ics-portfolio/releases/tag/portfolio-v1.0.5`

GitHub's reported asset digests match the release manifest. The public Gumroad
pages were re-read after saving and show `VERSION 0.7.0`; prices, quotas, seats,
refund rules and claim boundaries remain unchanged.

## Manual and visual evidence

The existing English and Chinese manual quality, PDF layout, typography and
contact-sheet evidence remains unchanged and passed the full regression suite.
Chinese editions remain controlled author-review materials; public GitHub
manual publication remains English-only.

## P0-P10 gate review

| Gate | Status | Current evidence and blocker |
|---|---|---|
| P0 Scope and authority | PASS | Five-product scope, version identities and standing authorization recorded. |
| P1 Source integrity | PASS | Public-only build, source hashes and release manifests verified. |
| P2 Reproducible packaging | PASS | Two independent builds produced identical artifact hashes. |
| P3 Automated verification | PASS | Python, Node, Ruff and TypeScript checks passed. |
| P4 Security and privacy | PASS | Local MIT tools remain bounded/read-only; secrets absent; D1 restore tested. |
| P5 Content and claims | PASS | English-manual scope and claim boundaries pass. |
| P6 Commercial and entitlement | PASS | Product-specific plans and API-key families remain isolated. |
| P7 UX and accessibility | PASS | Existing visual/accessibility checks remain unchanged and pass. |
| P8 Staging and rollback | PASS | Production dry-runs, restore drill, rollback targets and health baseline recorded. |
| P9 Real-sample validation | PASS | Five credible samples per product; 25/25 pass; independent review approved. |
| P10 Release operations | PASS | Production deployment, post-deploy smoke checks, rollback versions and monitoring route recorded. |

## Residual limits

1. The validator proves deterministic record semantics, not live agent behaviour.
2. The public framework corpus is normalized documentation, not vendor runtime
   certification or endorsement.
3. Collusion-risk signals are human-review prompts and never proof of intent.
4. Real-sample execution validates the declared record and product contracts;
   it does not prove future mission behaviour, actual contact or live customer
   outcomes.
5. Rollback targets are verified but must not be executed unless the release
   health gate fails.

## Claim boundary

The products evaluate written and authorized governance records. They do not
prove model alignment, safety, legal compliance, supplier cooperation,
institutional endorsement, absence of collusion or successful live rollback.
Operating and independent evidence require human confirmation.
