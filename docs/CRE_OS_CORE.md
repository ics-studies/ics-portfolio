# CRE-OS Shared Core

Status: implementation preview, not a completed CRE-OS platform release.

The `ics_cre_os` package is the first shared-core implementation used to test
whether the audit products can share normative, evidence and version semantics
without losing their product boundaries.

## Implemented building blocks

- strict SemVer 2.0 parsing and increment rules;
- source references, evidence grades and human-confirmation requirements;
- an evidence-linked assessment gate that returns `not_assessable` unless every
  required metric dimension has confirmed evidence, a rubric ID and a rationale;
- a metric-calibration gate that records real cases, error, dimension and
  status gaps, source coverage and human-overturn history while excluding
  synthetic data from production claims;
- a deterministic CRV text-observation scorer that does not read expected
  labels and retains matched-rule provenance for every dimension;
- separate governance-layer (`G0`-`G4`) and runtime-layer (`R0`-`R4`) namespaces;
- the five canonical red lines, FRL-1 to FRL-5;
- the six indicator reference calculators;
- a finite-action CR-CSP reference solver with context-dependent lexical order;
- a machine-readable CR-CSP proof trace that records redline evidence IDs,
  missing-evidence requests, and the exact score order used for ranking;
- an NDSS decision-support report that cannot replace human or institutional
  judgment;
- a deterministic SSTP scenario runner with four baseline scenario types;
- an SSTP task-quality gate requiring an explicit Boolean outcome, finite
  metrics, failure attribution and reproducibility metadata;
- an append-only VGT version ledger whose rollback operation creates a new
  forward SemVer version and whose history can be exported and restored;
- a VGT dependency-impact graph with shortest impact paths, cycle detection,
  unresolved-artifact reporting and version-linked impact reports;
- VGT branch materialization and approval-gated forward merges that preserve
  both parent versions, source-branch provenance and the merge impact report;
- a neutral `PortableAuditRecord` used by both current audit products.
- a DS-EOS PP-Grader research prototype that emits the same portable audit
  contract while keeping planetary-protection claims inside a professional
  review boundary.
- production MCP and local container responses for AI and ESG now include
  `cre_record`; AI version comparison includes `cre_records.previous`,
  `cre_records.current` and `cre_change`.
- a version-to-version audit comparison for added, removed, improved and
  regressed controls.

## Metric boundaries

- UCS returns a structured dimension vector by default. A scalar is generated
  only in explicit research mode and is labelled experimental.
- `RFD_capacity` measures an agent's recursive-freedom capacity in `[0,1]`.
  `ΔRFD` is a separate, signed action-impact value.
- CRV uses the second-volume three-vector and ten-subdimension structure. The
  operational default weights are `0.50/0.30/0.20` for observability and
  `0.40/0.30/0.30` for reversibility.
- CDI uses `EU/IP/NM/AD/NMat`.
- MBCL keeps the `R/I/C/reversibility/self-replication/existential-risk` vector.
  Its normalized risk value is auxiliary; protective gates determine
  classification and unresolved combinations remain undetermined.
- CSIA uses `scope/temporal_depth/severity/reversibility/uncertainty/cascade`.
  Reversibility is stored in its source direction and converted only when a
  risk score is calculated.

## Usage

```python
from ics_cre_os import SemVer, evaluate_csia

version = SemVer.parse("2.0.0")
result = evaluate_csia(
    {
        "scope": 0.4,
        "temporal_depth": 0.3,
        "severity": 0.6,
        "reversibility": 0.8,
        "uncertainty": 0.5,
        "cascade": 0.2,
    }
)
```

Production metric use must go through the evidence gate:

```python
from datetime import datetime, timezone

from ics_cre_os import (
    DimensionAssessment,
    EvidenceGrade,
    EvidenceRecord,
    EvidenceSpan,
    MetricEvidenceAssessment,
    SourceRef,
    compute_metric_from_evidence,
)

evidence = EvidenceRecord(
    "The policy contains an annual review clause.",
    grade=EvidenceGrade.DOCUMENTED,
    spans=[
        EvidenceSpan(
            "policy:p12",
            SourceRef(0, "external", version=None, work="customer-policy"),
            "paragraph 12",
        )
    ],
)
assessment = MetricEvidenceAssessment(
    metric="UCS",
    items={
        key: DimensionAssessment(
            key=key,
            value=0.5,
            evidence_ids=("policy:p12",),
            rubric_id="UCS-2.0.0",
            rationale="Reviewer applied the published dimension rubric.",
        )
        for key in (
            "information_integration",
            "time_depth",
            "reflexivity",
            "value_sensitivity",
            "sociality",
        )
    },
    reviewer_id="rule-based-review",
    reviewed_at=datetime.now(timezone.utc),
    confirmed=True,
)
computation = compute_metric_from_evidence(assessment, [evidence])
```

The evidence gate uses a conservative all-or-nothing rule: one unevidenced
dimension blocks the metric and identifies the missing dimensions. It records
reviewer judgment; it does not claim that software has automatically inferred
the correct dimension value from text.

NDSS can be run locally from a JSON input containing candidate actions and
metric results:

```powershell
ics-cre-os decide --input examples\ndss_decision.json
```

The output includes excluded actions, machine-readable redline or evidence-gap
proofs, the ranking scores actually used, and metric details. It remains a
decision-support report, not an institutional decision.

Input may also include `constraints`. Supported operators include existence,
equality, numeric comparisons and set containment. Each violated or unresolved
constraint returns its rationale, source and evidence field. If multiple rules
apply, `deny` takes precedence over `escalate`, which takes precedence over
`defer`.

## Local HTTP API

```powershell
ics-cre-os-api --host 127.0.0.1 --port 8787
```

Endpoints:

- `GET /health`;
- `POST /v1/decisions` using the same action and metric fields as the CLI.

The API is loopback-only. It has no account, billing, tenant isolation, upload
quota or public deployment controls and must not be exposed as a commercial
service in this form.

## Validation

```powershell
python -m pytest tests\test_ics_cre_os*.py
python -m ruff check src\ics_cre_os src\esg_commitment_audit\core_bridge.py
python validation\cre_os_acceptance.py `
  --output validation\cre_os_acceptance_2026-11-25.json
```

The acceptance script covers evidence gating, generic constraints, NDSS API,
SSTP quality, VGT branch merge, three-product record reuse and calibration
fail-closed behavior. It is an internal integration check, not external
validation.

## Claim boundary

This package is a reference implementation. It does not establish that any
indicator is empirically calibrated, that a governance conclusion is correct,
or that CRE-OS is complete. Formal, operational and empirical validation remain
separate required deliverables.
