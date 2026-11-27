# Professional Launch Review

Date: 2026-11-27

Decision: conditional GO for a founding-customer release

Decision owner: Xue Zhi Xin (ICS-TEC)

Reviewer: Codex

## Scope and boundary

This review covers the commercial, technical, security, support, refund and
release-control readiness of AI Alignment Revisability Audit and ESG Commitment
Audit. It is an internal professional readiness review, not an independent legal
opinion, tax opinion, statutory audit or certification.

The seller remains responsible for obtaining jurisdiction-specific legal and tax
advice when required. The product must not be described as legally certified,
externally validated or independently assured.

## Reviewed inputs

- bilingual product manuals and public claims boundaries;
- English privacy policy and terms of service;
- 14-day fair-use refund and cancellation policy;
- P4 security, privacy and dependency review;
- P7 visual and manual review;
- P8 local staging, migration, backup and rollback review;
- current GitHub, Cloudflare and Gumroad ownership and account facts; and
- local test, package, container and release-gate evidence.

## Findings

### Product and claims

The product descriptions state what is examined, what evidence is returned and
where the analysis stops. They do not claim AI safety certification, legal
compliance, assurance, scientific validation, greenwashing detection or truth
verification.

The AI and ESG products remain separate subscriptions with separate API-key
prefixes and plan-to-mode enforcement.

### Consumer terms and refunds

The public terms now match the approved commercial rule:

- first paid subscription only;
- 14-day fair-use window;
- no more than two non-failed audit jobs;
- no evidence-pack processing before the request;
- cancellation stops future renewal while paid-period access continues; and
- mandatory consumer rights are preserved.

Gumroad is configured to show the same text before live sales. The seller should
retain receipts, refund records and provider payout reports for accounting and
dispute handling.

### Privacy and data handling

The service discloses account data, submitted documents, billing identifiers and
technical logs. Source uploads are deleted after success or final failure;
reports normally expire after seven days. Customer content is not sold or used
to train general AI models.

Residual review items:

- qualified PRC counsel should confirm cross-border personal-information and
  consumer-law obligations for the seller's facts;
- if EU/EEA customers are actively targeted, the need for an Article 27
  representative should be confirmed;
- business customers submitting personal data should receive a current
  data-processing agreement and subprocessor list on request.

### Security and reliability

P4 findings were remediated. The final Standard security scan reported zero
reportable findings across eight reviewed surfaces. D1, R2 and Queue isolation,
upload limits, tenant authorization, provider webhook verification and rollback
paths were reviewed.

Cloudflare request logs remain enabled. The GitHub production-health workflow
probes the public service every fifteen minutes and opens an assigned incident
issue after a failure. Live provider behavior and deployed resource limits still
require post-deployment smoke tests.

### Commercial operations

Support route: `members@ics-studies.org`.

Incident owner: Xue Zhi Xin (ICS-TEC).

Response target: initial triage within four hours for a confirmed security,
availability or data-exposure incident; otherwise within one business day.

This is a best-effort sole-operator service, not a claim of twenty-four-hour
staffed coverage.

Payout route: Gumroad to the verified PayPal account. Payout timing, currency
conversion, tax and PRC foreign-exchange rules must be reconciled after each
payout.

## External validation decision

The founding-seat offer is designated as the paid validation cohort. No external
market validation is claimed before customers complete real workflows.

The decision owner explicitly directed that the first twenty founding-seat
customers may be acquired at launch and that product testing may continue after
publication. Launch therefore proceeds as a limited founding-customer release,
not as a claim of mature market validation.

Every material activation, audit-quality, refund or support failure must be
recorded and reviewed before expanding to non-founding customers.

## Launch conditions

Proceed only if:

1. production monitoring and incident issue delivery are verified;
2. D1 migration has a fresh backup and passes remote verification;
3. the API and MCP Workers deploy from the frozen source revision;
4. public, authenticated and activation smoke tests pass after deployment;
5. Gumroad descriptions contain the current product-specific price, refund,
   cancellation and support terms;
6. a no-charge test purchase and activation pass; and
7. any failed condition is rolled back before accepting live payment.

## Residual risks accepted by the decision owner

- no independent human legal or tax opinion has been completed;
- no real external customer has completed a workflow before launch;
- the first twenty customers are also the validation cohort;
- a sole operator cannot guarantee continuous twenty-four-hour response; and
- live provider behavior can differ from local tests.

These risks must be disclosed internally and must not be converted into public
claims of maturity or independent validation.
