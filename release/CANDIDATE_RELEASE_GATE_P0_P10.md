# ICS Candidate Release Gate P0-P10

Version: 1.0
Date: 2026-11-27
Status: adopted release policy

## Rule

No artifact may be labelled as an ICS **candidate release**, published to a
public repository, deployed to a production service or connected to a live
payment flow unless every required gate P0 through P10 has:

1. explicit `PASS` status;
2. a named reviewer;
3. a verification date;
4. at least one existing evidence artifact;
5. no unresolved blocking issue.

`PARTIAL`, `BLOCKED`, `FAIL` and `NOT_VERIFIED` all prevent candidate-release
status. There is no waiver by implication.

## P0 — Scope, authority and release manifest

Required evidence:

- exact product and version;
- supported clients and deployment modes;
- explicit author authorization for the external action;
- owner accounts verified;
- release manifest with artifact hashes.

Blocking failures:

- wrong GitHub account or missing organization-owner authorization;
- unresolved product name or repository owner;
- release scope differs from the approved manifest.

## P1 — Source integrity and provenance

Required evidence:

- clean reviewed diff;
- no secrets or confidential material in public artifacts;
- source/licence provenance;
- intended commit, tag and release branch;
- checksums for every distributed file.

Blocking failures:

- unexplained working-tree changes;
- unlicensed or unattributed third-party assets;
- public inclusion of Chinese manuals, private calibration data, customer data
  or unpublished second-edition material.

## P2 — Reproducible build and packaging

Required evidence:

- deterministic build command;
- wheel or package manifest;
- SHA-256 for every artifact;
- clean-environment installation;
- expected CLI, web or plugin entry points;
- removal/uninstall and upgrade where applicable.

Blocking failures:

- build depends on an undocumented local path;
- package imports fail after clean installation;
- artifact differs from the tested checksum.

## P3 — Automated correctness verification

Required evidence:

- complete test suite;
- lint and format checks;
- type checks;
- product acceptance scripts;
- calibration or benchmark gates where applicable;
- copied logs of command and result.

Blocking failures:

- any failed test;
- skipped mandatory gate without an approved applicability decision;
- stale evidence from a different revision.

## P4 — Security, privacy and dependency review

Required evidence:

- secret scan;
- dependency and licence inventory;
- static or security scan;
- threat model for public and multi-tenant surfaces;
- safe upload, quota, tenant isolation and deletion checks;
- privacy/data-retention review.

Blocking failures:

- exposed credential;
- unpatched critical or high-severity issue in a reachable path;
- cross-tenant access;
- undisclosed collection or use of customer data.

## P5 — Content, evidence and claim quality

Required evidence:

- reviewed English product manual;
- bilingual parity where a Chinese edition exists;
- no internal calibration data or confidential evidence in public files;
- explicit limitations and non-certification boundary;
- source references and dated sample outputs;
- legal-text review record.

Blocking failures:

- claim of safety, compliance, assurance or scientific validation without
  evidence;
- mismatched prices, quotas, product names or licence terms;
- public Chinese manual or internal review note.

## P6 — Commercial, entitlement and payment readiness

Required evidence:

- offer name, price, currency, renewal, taxes and refund;
- product-specific license verification;
- API-key activation and plan isolation;
- billing status synchronisation;
- test purchase without real charge;
- refund, cancellation and failed-renewal behaviour;
- support and escalation route.

Blocking failures:

- shared activation key across products;
- unlimited entitlement from one seat;
- inaccurate refund promise;
- failed license verification;
- production charge without approved live payment mode.

## P7 — UX, accessibility and rendered presentation

Required evidence:

- desktop and mobile screenshots;
- keyboard focus and contrast checks;
- reduced-motion behavior;
- English README, social preview and install path rendered correctly;
- English manual visual inspection;
- Chinese manual visual inspection where required;
- no clipped, overlapping, blank or unreadable page.

Blocking failures:

- broken installation or activation path;
- inaccessible primary control;
- inconsistent product order or naming;
- visible placeholder, mixed product, or stale screenshot.

## P8 — Staging, migration, rollback and domain readiness

Required evidence:

- production dry run;
- staging or equivalent smoke test;
- backup and restore drill;
- DNS/domain verification plan;
- repository redirect verification where migrating;
- rollback command and owner;
- current service health baseline.

Blocking failures:

- no rollback path;
- DNS owner or GitHub owner unknown;
- Cloudflare Pages/Worker continuity unverified;
- destructive repository transfer without redirect testing.

## P9 — External validation and professional review

Required evidence:

- three to five real external trial users for commercial GA;
- documented task completion and defects;
- user-facing correction log;
- qualified legal/tax review where required;
- domain-specific calibration or expert review where claims require it;
- confirmation that internal tests are not presented as external validation.

Blocking failures:

- no external users while claiming market validation;
- unresolved material defects from pilots;
- legal or tax dependency represented as completed without evidence.

## P10 — Release operations and post-release control

Required evidence:

- release notes and rollback version;
- monitoring and alert destination;
- incident response owner;
- customer support route;
- post-release smoke tests;
- conversion and error monitoring;
- scheduled review after launch.

Blocking failures:

- no alert destination;
- no customer support route;
- release tag cannot be reproduced;
- no rollback if the release fails.

## Gate record

The machine-readable record is:

```text
release/candidate-release-state.json
```

To verify that the current record is structurally valid and still blocked:

```powershell
python validation/candidate_release_gate.py --expect-blocked
```

To authorize a candidate release, validate that every gate is evidence-backed and
passing:

```powershell
python validation/candidate_release_gate.py
```

The second command must return success before any candidate-release label is
used. The first command is a safety check only; it does not authorize release.
