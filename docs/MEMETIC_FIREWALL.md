# Memetic Firewall

**An audit trail from provenance to action.**

Memetic Firewall is a neutral information-integrity evidence workbench. It
organizes claims, C2PA-compatible provenance, authorized amplification
observations, competing interpretations, corrections, appeals and named
institutional authority in one reviewable incident record.

**Status:** `0.1.0` public reference release.  
**Product type:** information-integrity evidence software and paid pilot.

[English manual](docs/manual-en.pdf) ·
[Institutional pilot](docs/INSTITUTIONAL_PILOT_OFFER.md) ·
[CRE-OS core](https://github.com/ics-studies/cre-os)

Memetic Firewall does not determine universal truth, infer political identity,
score an individual's loyalty or trustworthiness, prove coordination intent or
automatically remove content.

## The problem

Provenance tools, synthetic-media detectors, fact-checking systems, platform
exports, legal review and editorial decisions rarely preserve one common
record. Institutions cannot easily explain:

- what was known at the time;
- which method produced a signal and what it could establish;
- how content spread;
- which interpretations remained contested;
- what correction or appeal occurred; and
- who had authority to act.

## What it does

- inventories claims and evidence;
- records provenance and method versions;
- requires evidence for amplification observations;
- blocks unauthorized observation data;
- treats missing provenance as uncertainty, not falsity;
- requires a correction and appeal route;
- keeps coordination signals at human-review level;
- uses a positive allowlist for institutional actions;
- includes the shared MIT-Arbiter module; and
- produces a deterministic record and digest without a truth or person score.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
.\.venv\Scripts\python.exe -m pip install --no-deps "https://github.com/ics-studies/memetic-firewall/releases/download/v0.1.0/ics_memetic_firewall-0.1.0-py3-none-any.whl"
memetic-firewall status
memetic-firewall review --input examples\incident.json
```

## Institutional pilot

One fixed **US$3,500** payment covers the complete 45-day standard pilot and up
to 10 named reviewers. There is no subscription, usage charge or separate
MIT-Arbiter charge. At the end, stop with no further obligation or request one
annual continuation quote. See
[Institutional pilot offer](INSTITUTIONAL_PILOT_OFFER.md).

## Product boundary

Memetic Firewall does not establish absolute truth, prove intent or require
content removal. It preserves evidence, uncertainty, correction, appeal and
authority so authorized humans can act accountably.

## Licence and IP

Reference code is licensed under Apache License 2.0. Public reporting
specifications may use CC BY-SA 4.0 where marked. Detector models, adversarial
corpora, platform connectors, response playbooks, customer data and
certification remain separately controlled.

Copyright 2026 Xue Zhi Xin (ICS-TEC).
