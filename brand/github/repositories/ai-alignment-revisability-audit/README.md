<p align="center">
  <img src="./assets/social-preview.png" alt="AI Alignment Revisability Audit">
</p>

# AI Alignment Revisability Audit

**Can an AI policy change, be challenged and be rolled back without locking
people in?**

AI Alignment Revisability Audit reviews the written authority, revision routes,
affected-party safeguards, rollback controls and operating evidence of AI
policies, constitutions, model cards and governance frameworks.

It is an evidence product, not an AI-safety certificate.

[Website](https://ics-studies.org/en/) ·
[English manual](./docs/manual-en.pdf) ·
[Product plan](https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit)

**Product type:** hosted audit service and Codex/Claude MCP plugin.

## What it reviews

- alignment targets and normative hierarchy;
- accountable owners and amendment authority;
- review cadence, change triggers and deployment gates;
- version identifiers, change logs and prior-version access;
- notice, appeal, human review, refusal and exit;
- monitoring, audit logs and retention;
- rollback, suspension and deprecation;
- independent oversight and affected-party safeguards; and
- capability-gate and interruption evidence.

The general review covers 28 written controls. Five industry profiles add two
dedicated safeguards and return 30 controls.

Version 0.6.5 adds direct HTML/HTM input and stricter section-role handling for
combined reports, indexes and cross-document references while preserving the
model-card, policy and governance-framework evidence rules introduced in 0.6.4.

## Output

Each supported finding includes a control status, source location, rationale,
evidence grade, uncertainty and a claim boundary. Reports can be exported as
JSON, Markdown or HTML.

The product distinguishes:

1. an assertion that a control exists;
2. a documented procedure;
3. operating evidence that a procedure was exercised; and
4. independent evidence that a review occurred.

A higher grade requires artifacts, not stronger wording.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "git+https://github.com/ics-studies/ics-portfolio.git"
ai-revisability-audit audit examples\revisability_strong_policy.md
```

For the hosted Codex plugin:

```powershell
codex plugin marketplace add ics-studies/ai-alignment-revisability-audit --ref main
codex plugin add ai-alignment-revisability-audit@ics-studies-ai-audit
$env:ICS_AUDIT_API_KEY = "<AI API key>"
```

Example prompt:

```text
Use $ai-alignment-revisability-audit to review this AI policy for revision
authority, challenge routes, rollback evidence and missing operating artifacts.
```

## Useful for

- AI governance, policy and model-risk teams;
- internal audit, legal, compliance and assurance functions;
- procurement teams reviewing external models and vendors;
- AI developers preparing governance or regulatory evidence; and
- research teams comparing AI constitutions and policy changes.

## Product boundary

The audit reviews written evidence and submitted artifacts. It does not prove
model alignment, hidden intent, actual safety, legal compliance or control
operation. Missing text does not prove that an internal practice is absent.

Do not use the product to score an individual’s personality, political views,
employment, credit, insurance, education, immigration status or legal
culpability.

## Licence

Reference code is licensed under Apache License 2.0. Public methodology or formal
specifications may use CC BY-SA 4.0 where expressly marked. ICS names, hosted
operations, evidence-pack workflows, customer reports and certification remain
separately governed.

Copyright 2026 Xue Zhi Xin (ICS-TEC).
