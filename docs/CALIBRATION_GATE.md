# Metric Calibration Gate

Status updated: 2026-11-26. All six metrics now have a twenty-case provisional
source-adjudicated research benchmark. For UCS, RFD, CDI, MBCL and CSIA, the
benchmark uses the same twenty frozen public commitment cases through separately
documented structural crosswalks. This is internal cross-metric calibration,
not independent construct validation.

The calibration gate is deliberately separate from metric calculation. A metric
cannot be described as empirically calibrated merely because its deterministic
tests pass.

For each case, the gate records:

- metric and methodology version;
- input hash;
- expected and observed dimensions;
- expected and observed assessment status;
- source references;
- reviewer and adjudication reference;
- whether a prior assessment was human-overturned;
- whether the case is public, private or synthetic.

## Gate checks

- minimum number of cases;
- mean and maximum absolute dimension error;
- missing or extra dimension rate;
- status disagreement rate;
- source coverage;
- exclusion of synthetic data from production claims;
- presence of human-overturn records.

The default thresholds in `CalibrationPolicy` are engineering placeholders, not
author-ratified scientific standards. Any production claim must state the exact
policy values used.

## Current status

CRV now has a twenty-case source-adjudicated set and a deterministic
text-observation method. Under `CRV-CALIBRATION-POLICY-2026-11-25`, it records:

- 20 real cases, 13 AI and 7 ESG;
- 16 distinct organizations or public authorities;
- zero synthetic cases;
- zero missing dimensions;
- zero expected/observed status mismatches;
- mean absolute error 0.0845;
- maximum absolute error 0.300.

The provisional numeric gate therefore passes. This is internal research
calibration, not independent external validation. The cases and rules were
refined through the same review process, so the result must not be described as
a held-out scientific validation.

Commercial use is limited to a disclosure-bounded paid pilot. See
`CRV_COMMERCIAL_READINESS_v0.3.md` in the confidential calibration workspace.
The CRV result may not be marketed as proof of compliance, performance,
truthfulness, or actual operation.

UCS, RFD, CDI, MBCL and CSIA now each have a twenty-case source-adjudicated
benchmark containing public source hashes, case boundaries, expected and
observed vectors, at least one recorded review overturn and complete source
coverage. Their reports pass the declared internal numeric gate:

| Metric | Cases | MAE | Maximum error | Status mismatches |
|---|---:|---:|---:|---:|
| UCS | 20 | 0.042225 | 0.125 | 0 |
| RFD | 20 | 0.029219 | 0.220 | 0 |
| CDI | 20 | 0.044075 | 0.135 | 0 |
| MBCL | 20 | 0.015875 | 0.1025 | 1 |
| CSIA | 20 | 0.012229 | 0.050 | 0 |

The datasets and reproduction script are stored in the confidential calibration
workspace:

```text
.esg-commitment-audit-service/confidential/2027-program/
core-metric-calibration-v1/
```

The status remains `provisional_source_adjudicated_20_case`. The cross-metric
case transfer can establish internal reproducibility, but it cannot establish
that every construct has independent empirical validity.

Do not publish any metric as "externally validated", "scientifically proven" or
equivalent without an independent held-out evaluation. Each metric may state
"twenty-case source-adjudicated research benchmark" with the exact policy,
crosswalk and limitations attached.

## Command

```powershell
ics-cre-os calibration --input calibration-cases.json
```

The command exits with code `0` only when every gate check passes and with code
`1` otherwise.
