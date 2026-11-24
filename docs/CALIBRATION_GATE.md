# Metric Calibration Gate

Status: harness implemented; a five-case CRV draft discrepancy set exists, but
no six-metric production calibration set has passed.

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

CRV now has a five-case draft set and a deterministic text-observation method.
Its current draft mean absolute error is above the provisional threshold, so
CRV remains uncalibrated. UCS, RFD, CDI, MBCL and CSIA still have no real
calibration set. All six metrics therefore remain uncalibrated even though
their interfaces, evidence gates, bounds and deterministic tests are
implemented.

Do not publish a metric as "validated", "calibrated", "scientifically proven"
or equivalent until a real dataset passes an explicitly versioned policy.

## Command

```powershell
ics-cre-os calibration --input calibration-cases.json
```

The command exits with code `0` only when every gate check passes and with code
`1` otherwise.
