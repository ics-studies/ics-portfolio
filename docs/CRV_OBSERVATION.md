# CRV Text Observation v0.3

Status: deterministic research scorer with a twenty-case provisional
source-adjudicated calibration; not an externally validated or assurance-grade
metric.

`ics_cre_os.observe_crv` produces ten CRV subdimension scores from source text.
It does not receive or read the reviewer's expected scores. This separation is
intended to prevent a calibration case from grading itself.

## Method

The scorer uses explicit bilingual text rules for:

- signal clarity;
- verification cost in the ease direction;
- verification delay in the ease direction;
- capability match;
- incentive alignment;
- external constraints;
- monitoring intensity;
- physical reversibility;
- institutional reversibility;
- cognitive reversibility.

Every matched rule contributes a documented weight. Scores are bounded to
`[0,1]` and quantized to `0.05`. The result retains:

- matched rule IDs;
- matched text terms;
- a short rule rationale for each dimension;
- source-text SHA-256;
- method version.

Text shorter than the language-specific minimum returns `not_assessable`
instead of a fabricated score.

Version 0.3 adds context corrections derived from the first cross-source
calibration:

- restoring account access is not treated as physical restoration;
- generic references to law, regulation, audit, confidentiality, history, or
  consultation do not automatically create strong constraints or
  reversibility;
- contractual policy enforcement is distinguished from statutory enforcement;
- named enforcement and complaint routes are recognized only when the source
  states them;
- supplier codes, certifications, assurance standards, performance-linked
  compensation and human-intervention safeguards use explicit rule families;
- version retention, withdrawal of an AI system, and target revision remain
  separate concepts.

## Weight direction

`verification_cost` and `time_delay` use the source definitions where `1`
means easier or faster verification. High verification cost or long delay
therefore receives a lower score.

Annual-only disclosure lowers the time-delay score. Physical carbon removal or
offset is not treated as equivalent to restoring the prior physical state.

## Claim boundary

The scorer evaluates written structure. It does not prove that:

- the commitment was performed;
- the monitoring system operated;
- sanctions were imposed;
- rollback occurred;
- the source is legally compliant;
- the rule weights are empirically calibrated.

The current rules remain open to revision after author adjudication and more
real cases. Source disputes are resolved from public instruments and
supplementary documents, not by treating the theory author as a legal
adjudicator.
