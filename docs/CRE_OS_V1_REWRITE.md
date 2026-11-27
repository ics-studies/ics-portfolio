# CRE-OS v1.0.0 Code Rewrite

Date: 2026-11-25
Status: local implementation only; external release remains frozen.

## Decision

The previous CRE-OS code was a useful collection of reference algorithms, but
it was not yet a coherent platform. Different modules described the same
metric with different names, production metric calls did not require
uncertainty, NDSS could display point estimates without exposing their
uncertainty, and the emergency decision path used score keys that did not
exist.

This rewrite makes the following chain authoritative:

```text
normative source
  -> evidence-linked assessment
  -> uncertainty-bearing measurement
  -> metric result
  -> CR-CSP constraints and ranking
  -> NDSS decision-support report
  -> versioned artifact history
  -> reproducible stress-test record
```

The low-level calculators remain available as reference operators. Production
measurements should use `ics_cre_os.measurement.measure`.

## Normative boundaries

The implementation treats the following boundaries as fixed for this method
version:

- forbidden red lines are evaluated before ordinary principle scores;
- FRL-5 requires separate evidence for shutdown capability and rollback
  capability;
- routine ordering is `RFP > NRP > REV`;
- deep-uncertainty ordering is `REV > RFP > NRP`;
- existential-emergency ordering is `REV > NRP > RFP`;
- UCS returns a structured vector by default; a scalar is available only in
  explicit research mode;
- MBCL uses protective gates for the ordinal level and keeps `risk_norm` as an
  auxiliary value;
- CSIA keeps reversibility in its source direction until risk conversion;
- CSIA critical-dimension and existential-risk gates can override the ordinary
  score bands, as required by the second-volume definition;
- NDSS is decision support, not an institutional decision.

The canonical metric names in v1.0.0 are:

| ID | Method name |
|---|---|
| UCS | Universal Consciousness Scale |
| RFD | Recursive Freedom Degree |
| CRV | Commitment Reversibility and Verifiability |
| CDI | Civilizational Development Index |
| MBCL | Memetic Biosafety Containment Level |
| CSIA | Cosmic-Scale Impact Assessment |

## Measurement kernel

`MetricMethod` is now the single machine-readable method registry. It records
the method ID, English name, method version, scale type, output modes,
dimensions, normative source references, calibration status and claim boundary.

`MeasurementRequest` combines:

- a confirmed `MetricEvidenceAssessment`;
- the source records referenced by that assessment;
- a typed uncertainty envelope for every numeric dimension;
- optional declared weights;
- an explicit UCS research-mode flag.

`MeasurementResult` includes:

- the point estimate or component vector;
- a projected interval;
- component intervals;
- possible ordinal levels where relevant;
- missing dimensions;
- warnings and claim boundaries;
- a SHA-256 audit record covering the assessment, uncertainty and weights.

The kernel fails closed. A missing required dimension returns
`not_assessable`; an unevidenced dimension blocks calculation; a positive E3 or
E4 evidence grade still requires explicit human confirmation.

## Uncertainty engine

The v1.0.0 uncertainty engine distinguishes:

| Kind | Representation |
|---|---|
| risk | samples or an explicit interval |
| Knightian | a probability interval plus an ambiguity measure |
| deep | explicit scenarios and/or an unidentified-possibility flag |

Deep uncertainty cannot carry probability samples. Weighted sums and products
preserve interval bounds and retain the strongest uncertainty kind. If a deep
operation cannot align scenario IDs, the result keeps
`unidentified_possibility = true` rather than inventing a closed scenario set.

## Decision support

NDSS now accepts legacy metric results, evidence-gated metric computations and
canonical v1 measurements. Its report exposes:

- uncertainty kind and interval per metric;
- possible CSIA or MBCL levels;
- explicit uncertainty review requirements;
- a human-review flag whenever deep uncertainty, missing evidence or
  cross-level intervals remain unresolved.

An NDSS report does not authorize, deny or legitimize an action by itself.

## Compatibility

Existing imports and CLI reference commands remain available for compatibility.
They are not the canonical production path.

Canonical command:

```powershell
ics-cre-os measure --input measurement.json
```

Reference operator command:

```powershell
ics-cre-os metric ucs --input operator-input.json
```

Platform status:

```powershell
ics-cre-os status
```

## Validation

The local acceptance gate now covers ten integration checks, including the
measurement kernel and uncertainty engine. The platform gate covers sixteen
checks.

Recorded results:

- internal acceptance: `10/10`;
- platform structural gate: `16/16`;
- full Python test suite: `269 passed`;
- Ruff check and formatting check: pass.

## What this rewrite does not establish

- empirical calibration of UCS, RFD, CDI, MBCL or CSIA;
- independent validation of CRV's twenty-case calibration;
- that a written control operated in a real organization;
- legal, regulatory, safety, planetary-protection or launch approval;
- production security, tenant isolation or commercial readiness of the local
  CRE-OS API;
- permission to publish, deploy or sell any component.

## Author naming ruling

The author resolved the remaining English naming conflict on 2026-11-25:

- `CSIA`: **Cosmic-Scale Impact Assessment**
- `CRV`: **Commitment Reversibility and Verifiability**

These names are now authoritative across the code registry, documentation and
tests. Other English labels found in earlier source glossaries remain historical
variants and must not be used for current product presentation.
