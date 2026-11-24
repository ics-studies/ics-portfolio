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
