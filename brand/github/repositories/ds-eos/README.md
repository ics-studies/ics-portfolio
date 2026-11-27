<p align="center">
  <img src="./assets/social-preview.png" alt="DS-EOS Deep Space Ethics Operating System">
</p>

# DS-EOS

**Deep Space Ethics Operating System**

Structured ex-ante review for planetary protection, mission impact,
reversibility, resource fairness and institutional decision before a deep-space
action becomes difficult to reverse.

DS-EOS is decision-support software. It is not a COSPAR compliance certificate,
mission-assurance system, launch authorization or resource-rights determination.

[English manual](./docs/manual-en.pdf) ·
[CRE-OS core](https://github.com/ics-studies/cre-os)

**Product type:** institutional deep-space decision platform.

## Five modules

| Module | Function |
|---|---|
| PP-Grader | Planetary-protection triage using a PP-0 to PP-8 research scale |
| CSIA-Deep | Scope, time, severity, reversibility, uncertainty and cascade assessment |
| REV-Check | Physical, institutional and cognitive reversibility review |
| SRE-Fair | Structured space-resource fairness assessment |
| C-IRB-Space | Trigger, red-line, review-procedure and verdict support |

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "https://github.com/ics-studies/cre-os/releases/download/v1.0.1/ics_cre_os-1.0.1-py3-none-any.whl"
.\.venv\Scripts\python.exe -m pip install --no-deps "https://github.com/ics-studies/ds-eos/releases/download/v0.2.1/ics_ds_eos-0.2.1-py3-none-any.whl"
ds-eos status
```

Example:

```powershell
ds-eos pp-grade --input examples\pp_grader_mars_sample.json
```

## Product boundary

DS-EOS does not grant launch, sample-return, planetary-protection, legal or
resource-rights approval. It does not prove that a mission is safe or that a
rollback plan will work. Its scales and thresholds require domain calibration
and qualified human review.

## Licence

Public reference protocols and code may be licensed under Apache License 2.0.
Public formal specifications may use CC BY-SA 4.0 where marked. Mission data,
expert configurations, sensitive interfaces and customer evidence remain
separately controlled.

Copyright 2026 Xue Zhi Xin (ICS-TEC).
