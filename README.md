# ICS Product Portfolio

**Eight evidence systems for AI, ESG, long-horizon governance, biosafety and
information integrity.**

The ICS portfolio gives organisations a traceable way to test commitments,
governance structures, uncertainty and reversibility. AI Alignment
Revisability Audit and ESG Commitment Audit are the first hosted commercial
products. They are followed by the current-market institutional products,
the shared CRE-OS foundation and the longer-horizon DS-EOS and FCP-Stack
systems.

The product order below reflects current market urgency and purchase readiness.
It does not change stable product numbers, versions, repository names or URLs.

| Product | Product type | Version | Public route |
|---|---|---:|---|
| [AI Alignment Revisability Audit](https://github.com/ics-studies/ai-alignment-revisability-audit) | Review, Monitor, Exit Assurance and Codex/Claude MCP plugin | 0.7.0 | [Release](https://github.com/ics-studies/ai-alignment-revisability-audit/releases/tag/v0.7.0) · [Gumroad](https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit) |
| [ESG Commitment Audit](https://github.com/ics-studies/esg-commitment-audit) | Hosted audit service and Codex/Claude MCP plugin | 0.7.0 | [Release](https://github.com/ics-studies/esg-commitment-audit/releases/tag/v0.7.0) · [Gumroad](https://icsstudies.gumroad.com/l/esg-commitment-audit) |
| [SynBio-Guardian](https://github.com/ics-studies/synbio-guardian) | Controlled biosafety evidence workbench | 0.1.0 | [Release](https://github.com/ics-studies/synbio-guardian/releases/tag/v0.1.0) |
| [Memetic Firewall](https://github.com/ics-studies/memetic-firewall) | Provenance and correction evidence workbench | 0.1.0 | [Release](https://github.com/ics-studies/memetic-firewall/releases/tag/v0.1.0) |
| [IGT-Sovereign](https://github.com/ics-studies/igt-sovereign) | Intergenerational governance workbench | 0.1.0 | [Release](https://github.com/ics-studies/igt-sovereign/releases/tag/v0.1.0) |
| [CRE-OS](https://github.com/ics-studies/cre-os) | Open Python foundation and integration layer | 1.1.0 | [Release](https://github.com/ics-studies/cre-os/releases/tag/v1.1.0) |
| [DS-EOS](https://github.com/ics-studies/ds-eos) | Institutional deep-space decision platform | 0.3.0 | [Release](https://github.com/ics-studies/ds-eos/releases/tag/v0.3.0) |
| [FCP-Stack](https://github.com/ics-studies/fcp-stack) | Open protocol and exercise infrastructure | 0.2.0 | [Release](https://github.com/ics-studies/fcp-stack/releases/tag/v0.2.0) |

## 1. AI Alignment Revisability Audit

**Can an AI rule system be changed, challenged and rolled back?**

The product has three connected modes. Review checks written authority,
revision and rollback controls. Monitor maps material changes between approved
snapshots to governance controls. Exit Assurance distinguishes written exit
rights from tested export, deletion, substitution, shutdown, human takeover and
rollback evidence.

The approved scopes are `single_system`, `vendor_portfolio` and `multi_agent`.
The latter activates MIT-Arbiter as a shared module rather than a fourth
product.

The first 20 organisations retain the **US$99/month** Founding Review plan with
100 jobs per month. The approved capability ladder is Professional at
US$249/month, Assurance at US$499/month and Enterprise from US$1,500/month;
each tier is purchasable only when its matching checkout offer is active.

Install the Codex plugin:

```powershell
codex plugin marketplace add ics-studies/ai-alignment-revisability-audit --ref main
codex plugin add ai-alignment-revisability-audit@ics-studies-ai-audit
$env:ICS_AUDIT_API_KEY = "<AI API key>"
```

[Product plan](https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit) ·
[Release v0.7.0](https://github.com/ics-studies/ai-alignment-revisability-audit/releases/tag/v0.7.0) ·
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
[Release v0.7.0](https://github.com/ics-studies/esg-commitment-audit/releases/tag/v0.7.0) ·
[Activation](https://esg-commitment-audit-api.franka328162810.workers.dev/activate) ·
[English manual](docs/manuals/english/02_ESG_COMMITMENT_AUDIT_EN_v2.pdf) ·
[Customer guide](docs/PRODUCT_GUIDE.md)

## 3. SynBio-Guardian

**Connect biosafety evidence without storing hazardous biological payloads.**

SynBio-Guardian organizes policy, screening attestations, containment,
reviewers, approval, pause, revocation and external-review triggers in one
defensive governance record.

Commercial route: one **US$3,500** payment for one 45-day standard pilot and up
to 10 named reviewers. No subscription, usage charge or separate MIT-Arbiter
charge. At the end, stop or request one annual continuation quote.

```powershell
python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/synbio-guardian/releases/download/v0.1.0/ics_synbio_guardian-0.1.0-py3-none-any.whl"
synbio-guardian status
```

[Release](https://github.com/ics-studies/synbio-guardian/releases/tag/v0.1.0) ·
[English manual](docs/manuals/english/07_SYNBIO_GUARDIAN_EN_v2.pdf) ·
[Pilot enquiry](mailto:members@ics-studies.org?subject=SynBio-Guardian%20pilot)

## 4. Memetic Firewall

**Preserve the evidence behind an information-integrity decision.**

Memetic Firewall connects claims, C2PA-compatible provenance, authorized
amplification observations, competing interpretations, corrections, appeals and
institutional action authority without a truth score or automated removal.

Commercial route: one **US$3,500** payment for one 45-day standard pilot and up
to 10 named reviewers. No subscription, usage charge or separate MIT-Arbiter
charge. At the end, stop or request one annual continuation quote.

```powershell
python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/memetic-firewall/releases/download/v0.1.0/ics_memetic_firewall-0.1.0-py3-none-any.whl"
memetic-firewall status
```

[Release](https://github.com/ics-studies/memetic-firewall/releases/tag/v0.1.0) ·
[English manual](docs/manuals/english/08_MEMETIC_FIREWALL_EN_v2.pdf) ·
[Pilot enquiry](mailto:members@ics-studies.org?subject=Memetic%20Firewall%20pilot)

## Start an institutional pilot

Send one email to
[members@ics-studies.org](mailto:members@ics-studies.org?subject=ICS%20Institutional%20Pilot)
with the selected product, institution name and intended workflow. ICS replies
with one fixed-scope confirmation and one invoice. Payment reserves the kickoff
date. There is no account setup, product subscription or automatic charge.

## 5. IGT-Sovereign

**Make a long-horizon duty to future beneficiaries reviewable.**

IGT-Sovereign connects beneficiary assumptions, evidence, uncertainty, four
capital dimensions, revision authority, rollback and precedent in one decision
record.

Commercial route: one **US$3,500** payment for one 45-day standard pilot and up
to 10 named reviewers. No subscription, usage charge or separate MIT-Arbiter
charge. At the end, stop or request one annual continuation quote.

```powershell
python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/igt-sovereign/releases/download/v0.1.0/ics_igt_sovereign-0.1.0-py3-none-any.whl"
igt-sovereign status
```

[Release](https://github.com/ics-studies/igt-sovereign/releases/tag/v0.1.0) ·
[English manual](docs/manuals/english/06_IGT_SOVEREIGN_EN_v2.pdf) ·
[Pilot enquiry](mailto:members@ics-studies.org?subject=IGT-Sovereign%20pilot)

## 6. CRE-OS

**The shared evidence and uncertainty kernel.**

CRE-OS keeps evidence, assessments, uncertainty, red-line checks, decision
records and version history in one reproducible contract. Version 1.1.0
includes six metric contracts, CR-CSP constraints, NDSS decision support, SSTP
scenario checks, VGT version governance and SemVer-compatible records.

CRE-OS is not a retail subscription. The reference implementation is open; paid
work covers integration, enterprise connectors, private extensions,
certification, SLA and OEM support.

```powershell
python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
ics-cre-os status
```

[Release](https://github.com/ics-studies/cre-os/releases/tag/v1.1.0) ·
[English manual](docs/manuals/english/03_CRE_OS_EN_v2.pdf) ·
[Integration enquiry](mailto:members@ics-studies.org?subject=CRE-OS%20integration)

## 7. DS-EOS

**Deep-space decision support before an action becomes irreversible.**

DS-EOS organises planetary-protection triage, cosmic-scale impact, physical and
institutional reversibility, space-resource fairness and decision-review
evidence into five interoperable modules.

Commercial route: paid pilot, annual institutional licence, mission
assessment, expert review and professional services. The 0.3.0 package is a
local reference release and does not claim domain validation, COSPAR compliance
or launch approval.

```powershell
python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/ds-eos/releases/download/v0.3.0/ics_ds_eos-0.3.0-py3-none-any.whl"
ds-eos status
```

[Release](https://github.com/ics-studies/ds-eos/releases/tag/v0.3.0) ·
[English manual](docs/manuals/english/04_DS_EOS_EN_v2.pdf) ·
[Pilot enquiry](mailto:members@ics-studies.org?subject=DS-EOS%20pilot)

## 8. FCP-Stack

**An open protocol for acting under first-contact uncertainty.**

FCP-Stack links signal assessment, biosignature review, cross-species
translation, institutional response and international coordination without
declaring that contact occurred or authorising a reply.

Commercial route: paid simulation, tabletop exercises, training,
certification, institutional support and custom implementation. The protocol
itself remains open for scientific and institutional review.

```powershell
python -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
python -m pip install --no-deps "https://github.com/ics-studies/fcp-stack/releases/download/v0.2.0/ics_fcp_stack-0.2.0-py3-none-any.whl"
fcp-stack status
```

[Release](https://github.com/ics-studies/fcp-stack/releases/tag/v0.2.0) ·
[English manual](docs/manuals/english/05_FCP_STACK_EN_v2.pdf) ·
[Exercise enquiry](mailto:members@ics-studies.org?subject=FCP-Stack%20exercise)

## Shared architecture

```text
CRE-OS
  evidence gate, uncertainty records and version governance
  MIT-Arbiter: authority, responsibility, takeover and rollback evidence
       |
       +-- AI Alignment Revisability Audit
       +-- ESG Commitment Audit
       +-- DS-EOS
       +-- FCP-Stack
       +-- IGT-Sovereign
       +-- SynBio-Guardian
       +-- Memetic Firewall
```

The two hosted audits establish commercial use of the shared core. DS-EOS
turns it toward deep-space governance, while FCP-Stack publishes the protocol
layer for cross-institution exercises.

### Shared MIT-Arbiter module

MIT-Arbiter is a shared governance module, not a separate product or AI Audit
mode. It evaluates governance records and does not prove intent or operational
safety.

| Product | MIT-Arbiter use |
|---|---|
| AI Alignment Revisability Audit | AI alignment, oversight and exit assurance |
| ESG Commitment Audit | ESG evidence collection and assurance preparation |
| CRE-OS | Shared governance-record reference platform |
| DS-EOS | Decision support under deep uncertainty |
| FCP-Stack | First-contact signal review and response coordination |
| IGT-Sovereign | Intergenerational authority, evidence and rollback |
| SynBio-Guardian | Biosafety screening, authority and escalation records |
| Memetic Firewall | Provenance, correction and action-authority records |

The deterministic implementation and product-adapter registry live in CRE-OS.
The AI and ESG plugins expose the same four local read-only tools. DS-EOS and
FCP-Stack expose the shared `mit-arbiter` CLI through their product packages.

## Claims boundary

These products review documents, evidence and structured decision inputs. They
do not certify AI safety, legal compliance, audit assurance, environmental
performance, mission safety or the truth of an organisation's claims. Missing
evidence does not prove that an underlying practice is absent.

## Validation

The release suite covers the shared core, hosted API, MCP adapters, eight
product packages, calibration gates, rendered manuals, the 28-workflow scenario
matrix and 40 credible real samples across the five-product and three-
institutional-product matrices. External validation is limited to the
founding-customer release cohort and founding institutional pilots; internal
tests are not presented as independent validation.

## Licensing

Reference code is licensed under Apache License 2.0. Published methodology and
formal specifications may use CC BY-SA 4.0 where expressly marked. ICS names,
hosted operations, calibration assets, enterprise connectors, customer records
and certification remain separately governed.

Copyright 2026 Xue Zhi Xin (ICS-TEC).
