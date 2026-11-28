# AI Alignment Revisability Audit v0.6.4

Version `0.6.4` improves review quality across formal policies and model cards.

## What changed

- Adds document-kind detection and section-aware evidence.
- Rejects contents, headings and generic governance statements as control
  evidence.
- Fixes false positives for organisational hierarchy, execution order and
  generic transparency wording.
- Recognises model-card version identity, output feedback, bug-bounty routes,
  recurring evaluation and explicit uncertainty or limitation language.
- Uses the `RFP-AI-revisability-document-v0.3.0` methodology.

## Validation

The frozen external gate passes all 112 decisions with:

- 100% exact-grade accuracy;
- 100% positive precision;
- 100% positive recall; and
- 100% evidence coverage.

The held-out evaluation document is the Mistral 7B Instruct v0.3 model card.

## Install

```powershell
codex plugin marketplace add ics-studies/ai-alignment-revisability-audit --ref main
codex plugin add ai-alignment-revisability-audit@ics-studies-ai-audit
$env:ICS_AUDIT_API_KEY = "<AI API key>"
```

## Claims boundary

The audit reviews written evidence and submitted artifacts. It does not prove
model safety, alignment, legal compliance or actual control operation.
