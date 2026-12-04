# SynBio-Guardian

**Controlled biosafety evidence without storing hazardous biological payloads.**

SynBio-Guardian connects biosafety policy, screening attestations, containment
evidence, named authority and external-review triggers in one controlled review
record. It is designed for IBCs, research offices, biosafety officers and
authorized institutional reviewers.

**Status:** `0.1.0` public reference release.  
**Product type:** controlled biosafety-governance software and paid pilot.

[English manual](docs/manual-en.pdf) ·
[Institutional pilot](docs/INSTITUTIONAL_PILOT_OFFER.md) ·
[CRE-OS core](https://github.com/ics-studies/cre-os)

SynBio-Guardian is defensive only. It does not design, optimize or enable
biological material and does not replace an IBC, IRB, regulator or public-health
authority.

## The problem

Biosafety evidence is distributed across policies, synthesis screening,
containment records, committee files and institutional authority systems. The
institution often lacks one record showing:

- which policy and jurisdiction apply;
- what screening and containment claims were made;
- what evidence supports each claim;
- who may approve, pause or revoke the work;
- which external review is required; and
- what uncertainty remains open.

## What it does

- rejects nucleotide, amino-acid, plasmid and guide-RNA payloads;
- rejects requests to enhance, optimize, evade screening or increase
  transmissibility;
- validates policy, screening and containment evidence;
- requires reviewers and named approval, pause and revocation authorities;
- forces dual-use and cross-generational reviews into external-review states
  until completion evidence is supplied;
- includes the shared MIT-Arbiter module; and
- produces a deterministic defensive review and record digest.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
.\.venv\Scripts\python.exe -m pip install --no-deps "https://github.com/ics-studies/synbio-guardian/releases/download/v0.1.0/ics_synbio_guardian-0.1.0-py3-none-any.whl"
synbio-guardian status
synbio-guardian review --input examples\governance-record.json
```

## Institutional pilot

One fixed **US$3,500** payment covers the complete 45-day standard pilot and up
to 10 named reviewers. There is no subscription, usage charge or separate
MIT-Arbiter charge. At the end, stop with no further obligation or request one
annual continuation quote. See
[Institutional pilot offer](INSTITUTIONAL_PILOT_OFFER.md).

## Product boundary

SynBio-Guardian does not determine whether research is safe, lawful or
ethically justified, perform sequence screening, issue regulatory approval or
guarantee complete hazard detection.

## Licence and IP

Reference code is licensed under Apache License 2.0. Public defensive
specifications may use CC BY-SA 4.0 where marked. Hazard models, sensitive
thresholds, screening integrations, customer evidence, operational records and
certification remain separately controlled.

Copyright 2026 Xue Zhi Xin (ICS-TEC).
