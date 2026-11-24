# CRE-OS Core Benchmark

This benchmark measures the local reference implementations of five metric
calculators. It is an engineering throughput baseline, not a scientific
validation of the metrics and not an external customer benchmark.

```powershell
python benchmarks\cre_os_core\benchmark.py --iterations 10000
```

Results depend on the machine and Python runtime. Store each measured result
with its date and environment; never replace a measured result with a design
target.

## CR-CSP scale baseline

```powershell
python benchmarks\cre_os_core\crcsp_scale.py `
  --sizes 100 1000 5000 `
  --output validation\cre_os_crcsp_scale_2026-11-25.json
```

The scale baseline verifies that exclusions, ranking positions and proof
entries are emitted for each measured size. It is an engineering throughput
measurement, not evidence that normative decisions are correct.

The generic-rule baseline adds serializable threshold rules without arbitrary
Python callbacks:

```powershell
python benchmarks\cre_os_core\crcsp_scale.py `
  --sizes 5000 `
  --constraint-count 20 `
  --output validation\cre_os_crcsp_constraint_scale_2026-11-25.json
```

## SSTP task-quality baseline

```powershell
python benchmarks\cre_os_core\sstp_quality.py `
  --output validation\cre_os_sstp_quality_2026-11-25.json
```

The baseline runs all four standard harness scenarios twice with fixed seeds.
It validates reproducibility and the task-quality contract, not the empirical
validity of scenario parameters or risk forecasts.
