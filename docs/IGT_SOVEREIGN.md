# IGT-Sovereign

**Evidence for duties owed to future beneficiaries.**

IGT-Sovereign is an institutional governance workbench for sovereign funds,
public pensions, endowments and other long-lived capital. It turns a claimed
long-horizon duty into one reviewable record of beneficiaries, evidence,
uncertainty, affected capital, revision authority, rollback and precedent.

**Status:** `0.1.0` public reference release.  
**Product type:** institutional governance software and paid pilot.

[English manual](docs/manual-en.pdf) ·
[Institutional pilot](docs/INSTITUTIONAL_PILOT_OFFER.md) ·
[CRE-OS core](https://github.com/ics-studies/cre-os)

IGT-Sovereign is not a trustee, investment adviser, legal opinion, fiduciary
determination or regulatory-certification service.

## The problem

Institutions already hold financial scenarios, ESG ratings, actuarial
projections, legal opinions and committee minutes. They often cannot show one
coherent answer to:

- which future interests were considered;
- what evidence and assumptions supported the decision;
- which effects fall on natural, knowledge, possibility and negative-entropy
  capital;
- what uncertainty remains unresolved;
- how future option space is affected;
- who can approve, amend, pause or roll back the decision; and
- how the case compares with earlier precedents.

IGT-Sovereign preserves those elements instead of hiding them in a composite
score.

## What it does

- validates a long-horizon decision record;
- requires explicit future-beneficiary scope and horizon;
- checks source evidence, SHA-256, use basis and evidence grade;
- requires rollback, exit and compensation analysis for irreversible decisions;
- records decision, revision and review authority;
- embeds the shared MIT-Arbiter governance module;
- produces a deterministic JSON review and record digest; and
- can be packaged with a local review workspace for a paid pilot.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.1.0/ics_cre_os-1.1.0-py3-none-any.whl"
.\.venv\Scripts\python.exe -m pip install --no-deps "https://github.com/ics-studies/igt-sovereign/releases/download/v0.1.0/ics_igt_sovereign-0.1.0-py3-none-any.whl"
igt-sovereign status
igt-sovereign review --input examples\decision.json
```

## Institutional pilot

One fixed **US$3,500** payment covers the complete 45-day standard pilot and up
to 10 named reviewers. There is no subscription, usage charge or separate
MIT-Arbiter charge. At the end, stop with no further obligation or request one
annual continuation quote. See
[Institutional pilot offer](INSTITUTIONAL_PILOT_OFFER.md).

## Product boundary

IGT-Sovereign does not decide whether an investment is financially or morally
good and does not infer the preferences of future people. It makes the
institution's stated reasoning, evidence and unresolved choices reviewable.

## Licence and IP

Reference code is licensed under Apache License 2.0. Published interface and
methodology text may use CC BY-SA 4.0 where marked. Client portfolios, contract
templates, regulatory mappings, connector configurations, calibration assets
and decision records remain separately controlled. ICS names and certification
marks are not granted by the code licence.

Copyright 2026 Xue Zhi Xin (ICS-TEC).
