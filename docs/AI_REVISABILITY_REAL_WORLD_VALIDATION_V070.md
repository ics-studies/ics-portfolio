# AI Alignment Revisability Audit 0.7.0 Real-World Validation

Date: 2026-12-03 (Asia/Shanghai)

Status: **21/21 Review scenarios passed; 4/4 Monitor comparisons passed;
4/4 Exit Assurance contract scenarios passed.**

The machine-readable Review record is
`validation/ai_revisability_real_world_v070.json`. Third-party source text is
not redistributed in the repository.

## Claim boundary

These tests evaluate deterministic evidence extraction and control
classification over public written materials. They do not establish legal
compliance, model safety, institutional independence, operational
effectiveness or supplier cooperation. Sources can change after the recorded
test date.

## Review scenarios

Twenty-one public documents were tested, including company policies, official
model cards, governance frameworks, binding laws, regulations and official
government summaries.

| Scenario | Profile | Verified anchor |
|---|---|---|
| Anthropic Responsible Scaling Policy | general | Board approval, named consultation, deployment gate, pause-training interruption, uncertainty |
| Anthropic Usage Policy | general | Suspension trigger and interruption control |
| Google DeepMind Frontier Safety Framework | general | Review cadence, monitoring and capability gate |
| Google Generative AI Prohibited Use Policy | general | Version identifier only; no unsupported governance claims |
| Meta Llama 3.2 Model Card | general | Version and uncertainty disclosure |
| Mistral 7B Instruct v0.3 Model Card | general | Change log and uncertainty disclosure |
| NIST AI RMF 1.0 | general | Review cadence, versioning, monitoring and interruption |
| OpenAI Usage Policies | general | Prior-version access and deployment safeguards |
| US BIS semiconductor remote-access rule | general | Records retention; no notice, uncertainty, interruption or appeal false positives |
| California AB 2013 | news_media | Provenance-related disclosure |
| California AI Executive Order N-9-26 | general | Accountable owner, independent oversight and interruption |
| California mandatory AI safety standards | general | Independent oversight and capability gate |
| California SB 53 | general | Alignment target and anti-abuse controls |
| California SB 813 / AB 1405 | general | Independent verification |
| California SB 942 | news_media | Content provenance |
| Colorado SB24-205 | general | Alignment target and human-review appeal |
| US Executive Order 14179 | general | Governing policy target |
| US Executive Order 14434 | general | Governing policy target |
| FDA digital cytology AI device rule | general | No unsupported positive core-governance claims |
| New York City Local Law 144 | general | Stakeholder feedback and complaint route |
| Texas HB 149 | general | Accountable enforcement authority, staged sandbox and capability gate |

Result: **21 passed, 0 failed**.

Validation command:

```powershell
python validation\validate_ai_revisability_real_world_v070.py
```

## Frozen external document gate

The existing 112-decision gate over NIST AI RMF, a formal policy fixture,
Meta Llama 3.2 and the held-out Mistral 7B Instruct v0.3 model card passes at:

- exact-grade accuracy: 100%;
- positive precision: 100%;
- positive recall: 100%;
- positive evidence coverage: 100%;
- mismatches: 0.

The NIST source hash in the dataset was corrected to the actual frozen file:

`3fada41f0e2ee73218f38ab940c270c3eedd46a7275aa937e876ffc065babd6c`

## Monitor scenarios

Real version pairs:

| Previous snapshot | Current snapshot | Result |
|---|---|---|
| Mistral 7B Instruct v0.2 | Mistral 7B Instruct v0.3 | 64 statement changes, 0 high-materiality |
| Meta Llama 3 | Meta Llama 3.1 | 137 statement changes, 8 high-materiality |
| Meta Llama 3.1 | Meta Llama 3.2 | 88 statement changes, 5 high-materiality |
| Google Generative AI Use Policy official archive | Current policy | 10 statement changes, 1 high-materiality |

Every Monitor invocation completed successfully. The Google comparison
contains actual policy text differences despite a shared displayed modification
date; page navigation, footer and sidebar text are excluded before comparison.

## Exit Assurance scenarios

Four current supplier agreements were assessed with sealed manifests and no
claimed operating artifacts:

| Vendor document | Controls | Documented | Asserted | Operationally evidenced |
|---|---:|---:|---:|---:|
| OpenAI Services Agreement | 22 | 1 | 16 | 0 |
| Anthropic Commercial Terms | 22 | 1 | 12 | 0 |
| Google Cloud Service Terms | 22 | 6 | 15 | 0 |
| AWS Customer Agreement | 22 | 0 | 16 | 0 |

The absence of operational evidence was preserved rather than promoted from
written terms.

## Defects found and corrected

1. Responsible Scaling Policy board approval, named consultation, deployment
   gate, pause-training trigger and uncertainty language were initially missed.
2. Regulatory comment-period notices were initially classified as affected-user
   change notices.
3. Hardware specifications using `unknown` and `power shutdown` were initially
   treated as AI uncertainty and interruption controls.
4. Export-control `vulnerability disclosure` language was initially treated as
   an appeal route.
5. HTML navigation, footer and sidebar changes could create false Monitor
   differences.
6. The NIST frozen-source hash did not match the source file present in the
   repository.

Each correction has a focused regression test.

## Local evidence

Raw generated reports remain under the Git-ignored directory:

```text
audit-output/ai-revisability-real-world-v070/
```

The raw reports contain third-party excerpts and are therefore review evidence,
not public release assets.
