# FCP-Stack First Contact Protocol Stack

Status: local five-module protocol reference established on 2026-11-25.

## Purpose

FCP-Stack organizes verification, translation, communication and coordination
steps before, during and after a possible First Contact event.

The product is a protocol and audit framework. It does not decide that contact
occurred, interpret extraterrestrial intent, determine whether humanity should
reply, or replace scientific, legal, national-security or international
authorities.

## Modules

| Module | Function |
|---|---|
| Signal Assessment & Response Protocol | Records multi-station verification, interference exclusion and disclosure stage |
| Biosignature Assessment Protocol | Tests chain of custody, contamination controls, independent replication and containment |
| Cross-Species Normative Translation Layer | Preserves multiple interpretations, cultural perspectives and untranslatable segments |
| Social & Institutional Response Playbook | Produces a staged disclosure and correction sequence |
| International Coordination & Governance Interface | Records jurisdictions, organizations, security interfaces and dispute routes |

## Commands

```powershell
fcp-stack status
fcp-stack review --input event.json
fcp-stack review --input event.json --format core
```

## MIT-Arbiter module

MIT-Arbiter is a shared governance module, not a separate product or AI Audit
mode. The FCP-Stack product context is **First-contact signal review and
response coordination**. It evaluates governance records and does not prove
intent or operational safety.

Use the module in exercises that involve multiple reviewing agents or
institutions: signal handoffs, translation responsibility, escalation rules,
human takeover and response rollback. It does not detect a signal, interpret
extraterrestrial intent or authorise a reply.

```powershell
fcp-stack mit-arbiter assess examples\mit-arbiter\bundle.yaml --format json
fcp-stack mit-arbiter compare previous.yaml current.yaml --format json
fcp-stack mit-arbiter pressure-test examples\mit-arbiter\bundle.yaml
```

## Validation

```powershell
python validation\fcp_stack_acceptance.py `
  --output validation\fcp_stack_completion_2026-11-25.json
```

## Boundary

FCP-Stack is open protocol infrastructure for exercises and institutional
discussion. It is not evidence that an event occurred, a reply decision, a
public-communication authorization, or an operating authority.
