# ICS Portfolio Candidate Release Manifest

Candidate: `ics-portfolio-1.0.1`

Release batch date: 2026-11-28

Status: **READY FOR FOUNDING CUSTOMER RELEASE**

## Scope

This patch release contains all five market-facing products in the approved
order:

1. AI Alignment Revisability Audit `0.6.2`, release build `build.2`
2. ESG Commitment Audit `0.6.2`, release build `build.2`
3. CRE-OS `1.0.1`
4. DS-EOS `0.2.1`
5. FCP-Stack `0.1.1`

Only English manuals are in the public release scope. Chinese manuals and
controlled review material remain internal.

## Artifact hashes

| Product | Version | Artifact SHA-256 |
|---|---:|---|
| AI Alignment Revisability Audit | 0.6.2+build.2 | `9b91976701f5f0e0d796aeec2d8dbb41f9faf5f2f71ad08589ff24f5d488a49a` |
| ESG Commitment Audit | 0.6.2+build.2 | `9bdb29b20295c99ceb266ca9387a57daac47509fc6e09963f6a93c6eef8d7c4e` |
| CRE-OS | 1.0.1 | `735588de6e4963c3e82f1b3b53b465ec250fa8a3bc49646db658ee65dab3c4b2` |
| DS-EOS | 0.2.1 | `5fa229828ec2a10e8aecde70ca7e2ac0b0731f4c3c5fdfd6e4e99244c5da51cd` |
| FCP-Stack | 0.1.1 | `0bf9be329c96d3f43cf79436af2c44186619e032a0908c3182a7c08028254331` |

## Distribution corrections

- The root catalog now identifies all five products, their product type,
  version and commercial route.
- Codex installation points to the independent
  `ics-studies-ai-audit` and `ics-studies-esg-audit` markets.
- CRE-OS, DS-EOS and FCP-Stack use their direct Release wheel URLs and shared
  CRE-OS dependency.
- The Worker now publishes a product page for each of the five products.
- The retired Recursive Freedom product page is removed; legacy URLs redirect
  to the AI Alignment Revisability Audit.
- CRE-OS status now matches the approved founding-customer release gate while
  continuing to report scientific completion as false.

## Source and production

- Source branch: `codex/portfolio-1.0.1`
- Source commit: `b146fab4d221e89635268146f05b32dedb731dbe`
- Planned tag: `portfolio-v1.0.1`
- Production Worker version: `46a5bae8-12c3-4b18-908e-d8d97abbabc9`

The complete machine-readable manifest is
`release/candidate-release-manifest-2026-11-28.json`.

## Authorization

The author authorized completion of the remaining deployment work on
2026-11-28. P0-P10 remain passing for the owner-approved founding-customer
release.
