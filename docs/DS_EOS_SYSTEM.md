# DS-EOS Deep Space Ethics Operating System

Status: local five-module reference integration established on 2026-11-25.

## Scope

DS-EOS provides structured ex-ante review support for deep-space activities. It
does not grant launch, sample-return, planetary-protection, resource-rights or
legal approval.

## Modules

| Module | Function |
|---|---|
| PP-Grader | Extends planetary-protection triage into an ICS PP-0 to PP-8 research scale |
| CSIA-Deep | Six-dimensional impact assessment with DU-1 to DU-4 uncertainty handling |
| REV-Check | Physical, institutional and cognitive reversibility analysis |
| SRE-Fair | Six-dimensional space-resource fairness assessment |
| C-IRB-Space | Trigger detection, redline scan, review procedure, voting and verdict support |

The five modules share `PortableAuditRecord` output where a portable product
record is required.

## Commands

```powershell
ds-eos status
ds-eos pp-grade --input examples\pp_grader_mars_sample.json
ds-eos csia-deep --input action.json
ds-eos rev-check --input rev.json
ds-eos sre-fair --input allocation.json
ds-eos cirb-review --input proposal.json
```

Legacy PP-Grader entry point remains available as `ds-eos-pp-grader`.

## MIT-Arbiter module

MIT-Arbiter is a shared governance module, not a separate product or AI Audit
mode. The DS-EOS product context is **Decision support under deep uncertainty**.
It evaluates governance records and does not prove intent or operational safety.

Use the module to review multi-agent mission analysis, scientific review,
institutional approval, responsibility handoffs and escalation of irreversible
decisions. DS-EOS evaluates the submitted record structure; it does not run the
agents, enforce an approval or authorise the mission.

```powershell
ds-eos mit-arbiter assess examples\mit-arbiter\bundle.yaml --format json
ds-eos mit-arbiter compare previous.yaml current.yaml --format json
ds-eos mit-arbiter pressure-test examples\mit-arbiter\bundle.yaml
```

## Validation

```powershell
python validation\ds_eos_acceptance.py `
  --output validation\ds_eos_completion_2026-11-25.json
```

Recorded result: 6/6 checks passed.

## Boundary

DS-EOS is a decision-support and discussion system. It is not a COSPAR
compliance certificate, mission-assurance system, launch authorization,
resource title, or substitute for a planetary-protection officer.
