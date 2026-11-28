# ICS Product Portfolio

**Five evidence systems for AI, ESG and long-horizon governance.**

The ICS portfolio gives organisations a traceable way to test commitments,
governance structures, uncertainty and reversibility. AI Alignment
Revisability Audit and ESG Commitment Audit are the first hosted commercial
products. CRE-OS is the shared technical foundation. DS-EOS and FCP-Stack apply
the same evidence discipline to deep-space and first-contact decisions.

| Product | Product type | Version | Public route |
|---|---|---:|---|
| [AI Alignment Revisability Audit](https://github.com/ics-studies/ai-alignment-revisability-audit) | Hosted audit service and Codex/Claude MCP plugin | 0.6.4 | [Release](https://github.com/ics-studies/ai-alignment-revisability-audit/releases/tag/v0.6.4%2Bbuild.1) · [Gumroad](https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit) |
| [ESG Commitment Audit](https://github.com/ics-studies/esg-commitment-audit) | Hosted audit service and Codex/Claude MCP plugin | 0.6.4 | [Release](https://github.com/ics-studies/esg-commitment-audit/releases/tag/v0.6.4%2Bbuild.1) · [Gumroad](https://icsstudies.gumroad.com/l/esg-commitment-audit) |
| [CRE-OS](https://github.com/ics-studies/cre-os) | Open Python foundation and integration layer | 1.0.1 | [Release](https://github.com/ics-studies/cre-os/releases/tag/v1.0.1) |
| [DS-EOS](https://github.com/ics-studies/ds-eos) | Institutional deep-space decision platform | 0.2.1 | [Release](https://github.com/ics-studies/ds-eos/releases/tag/v0.2.1) |
| [FCP-Stack](https://github.com/ics-studies/fcp-stack) | Open protocol and exercise infrastructure | 0.1.1 | [Release](https://github.com/ics-studies/fcp-stack/releases/tag/v0.1.1) |

## 1. AI Alignment Revisability Audit

**Can an AI rule system be changed, challenged and rolled back?**

The product reviews written authority, revision routes, rollback controls,
affected-party safeguards and operating evidence in AI policies,
constitutions, model cards and governance frameworks. It covers 28 general
controls and adds two product-specific safeguards in each of five industry
profiles. Version 0.6.4 detects the document format, prefers section-relevant
evidence and applies a frozen multi-format quality gate across formal policies,
a governance framework and two official model cards.

Commercial offer: **US$99/month**, one organisation, one shared API key and up
to 100 policy or evidence-pack jobs per month. The founding offer is limited to
the first 20 customer organisations.

Install the Codex plugin:

```powershell
codex plugin marketplace add ics-studies/ai-alignment-revisability-audit --ref main
codex plugin add ai-alignment-revisability-audit@ics-studies-ai-audit
$env:ICS_AUDIT_API_KEY = "<AI API key>"
```

[Product plan](https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit) ·
[Release v0.6.4 build.1](https://github.com/ics-studies/ai-alignment-revisability-audit/releases/tag/v0.6.4%2Bbuild.1) ·
[Activation](https://esg-commitment-audit-api.franka328162810.workers.dev/ai-revisability-audit/activate) ·
[English manual](docs/manuals/english/01_AI_ALIGNMENT_REVISABILITY_AUDIT_EN_v2.pdf)

## 2. ESG Commitment Audit

**Trace every sustainability promise back to its source.**

The product extracts commitments from long ESG and climate reports, records
page or paragraph evidence and tests whether each commitment can be observed,
assigned and revised. It returns an evidence matrix rather than an assurance or
greenwashing verdict.

Commercial offer: **US$29/month**, one organisation, one shared API key and up
to 100 audited documents per month. The founding offer is limited to the first
20 customer organisations.

Install the Codex plugin:

```powershell
codex plugin marketplace add ics-studies/esg-commitment-audit --ref main
codex plugin add esg-commitment-audit@ics-studies-esg-audit
$env:ICS_AUDIT_API_KEY = "<ESG API key>"
```

[Product plan](https://icsstudies.gumroad.com/l/esg-commitment-audit) ·
[Release v0.6.4 build.1](https://github.com/ics-studies/esg-commitment-audit/releases/tag/v0.6.4%2Bbuild.1) ·
[Activation](https://esg-commitment-audit-api.franka328162810.workers.dev/activate) ·
[English manual](docs/manuals/english/02_ESG_COMMITMENT_AUDIT_EN_v2.pdf) ·
[Customer guide](docs/PRODUCT_GUIDE.md)

## 3. CRE-OS

**The shared evidence and uncertainty kernel.**

CRE-OS keeps evidence, assessments, uncertainty, red-line checks, decision
records and version history in one reproducible contract. Version 1.0.1
includes six metric contracts, CR-CSP constraints, NDSS decision support, SSTP
scenario checks, VGT version governance and SemVer-compatible records.

CRE-OS is not a retail subscription. The reference implementation is open; paid
work covers integration, enterprise connectors, private extensions,
certification, SLA and OEM support.

```powershell
python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.0.1/ics_cre_os-1.0.1-py3-none-any.whl"
ics-cre-os status
```

[Release](https://github.com/ics-studies/cre-os/releases/tag/v1.0.1) ·
[English manual](docs/manuals/english/03_CRE_OS_EN_v2.pdf) ·
[Integration enquiry](mailto:members@ics-studies.org?subject=CRE-OS%20integration)

## 4. DS-EOS

**Deep-space decision support before an action becomes irreversible.**

DS-EOS organises planetary-protection triage, cosmic-scale impact, physical and
institutional reversibility, space-resource fairness and decision-review
evidence into five interoperable modules.

Commercial route: paid pilot, annual institutional licence, mission
assessment, expert review and professional services. The 0.2.1 package is a
local reference release and does not claim domain validation, COSPAR compliance
or launch approval.

```powershell
python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.0.1/ics_cre_os-1.0.1-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/ds-eos/releases/download/v0.2.1/ics_ds_eos-0.2.1-py3-none-any.whl"
ds-eos status
```

[Release](https://github.com/ics-studies/ds-eos/releases/tag/v0.2.1) ·
[English manual](docs/manuals/english/04_DS_EOS_EN_v2.pdf) ·
[Pilot enquiry](mailto:members@ics-studies.org?subject=DS-EOS%20pilot)

## 5. FCP-Stack

**An open protocol for acting under first-contact uncertainty.**

FCP-Stack links signal assessment, biosignature review, cross-species
translation, institutional response and international coordination without
declaring that contact occurred or authorising a reply.

Commercial route: paid simulation, tabletop exercises, training,
certification, institutional support and custom implementation. The protocol
itself remains open for scientific and institutional review.

```powershell
python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.0.1/ics_cre_os-1.0.1-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/fcp-stack/releases/download/v0.1.1/ics_fcp_stack-0.1.1-py3-none-any.whl"
fcp-stack status
```

[Release](https://github.com/ics-studies/fcp-stack/releases/tag/v0.1.1) ·
[English manual](docs/manuals/english/05_FCP_STACK_EN_v2.pdf) ·
[Exercise enquiry](mailto:members@ics-studies.org?subject=FCP-Stack%20exercise)

## Shared architecture

```text
CRE-OS
  evidence gate, uncertainty records and version governance
       |
       +-- AI Alignment Revisability Audit
       +-- ESG Commitment Audit
       +-- DS-EOS
       +-- FCP-Stack
```

The two hosted audits establish commercial use of the shared core. DS-EOS
turns it toward deep-space governance, while FCP-Stack publishes the protocol
layer for cross-institution exercises.

## Claims boundary

These products review documents, evidence and structured decision inputs. They
do not certify AI safety, legal compliance, audit assurance, environmental
performance, mission safety or the truth of an organisation's claims. Missing
evidence does not prove that an underlying practice is absent.

## Validation

The local regression suite covers the shared core, hosted API, MCP adapters,
five product packages, calibration gates and rendered manuals. External
validation is deliberately limited to the founding-customer release cohort;
internal tests are not presented as independent validation.

## Licensing

Reference code is licensed under Apache License 2.0. Published methodology and
formal specifications may use CC BY-SA 4.0 where expressly marked. ICS names,
hosted operations, calibration assets, enterprise connectors, customer records
and certification remain separately governed.

Copyright 2026 Xue Zhi Xin (ICS-TEC).
