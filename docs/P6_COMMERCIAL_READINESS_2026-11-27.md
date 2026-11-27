# P6 Commercial Readiness Review

Date: 2026-11-27

Status: PASS for a limited founding-customer release

Owner: Xue Zhi Xin (ICS-TEC)

## Public offers

| Product | Gumroad URL | Price | Founding capacity |
|---|---|---:|---:|
| AI Alignment Revisability Audit | `https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit` | US$99/month | first 20 customer organizations |
| ESG Commitment Audit | `https://icsstudies.gumroad.com/l/esg-commitment-audit` | US$29/month | first 20 customer organizations |

Both public product pages and both custom refund settings now contain:

- the product-specific price and quota;
- the 14-day fair-use refund guarantee;
- the two-non-failed-job limit;
- no-evidence-pack processing before an AI refund request;
- cancellation of future renewal with access through the paid period;
- `members@ics-studies.org` as the support route; and
- the service and claims boundaries.

The AI Gumroad maximum is 21 because Gumroad reserves one active membership
slot for the creator account while displaying 20 remaining customer seats. The
D1 founding-seat guard remains authoritative at 20 organizations.

## No-charge purchase tests

Gumroad identified both purchases as creator test purchases and explicitly
stated that no payment method would be charged.

### AI product

- purchase: successful;
- activation plan: `ai-founding-team`;
- monthly limit: 100 jobs;
- account preflight: HTTP 200;
- accepted AI Revisability job: HTTP 202;
- final job state: `completed`;
- report retrieval: HTTP 200;
- report type: `ai-alignment-revisability`;
- deletion: HTTP 204;
- wrong-product ESG mode: HTTP 403;
- test organization removed from D1 after verification.

### ESG product

- purchase: successful;
- activation plan: `founding-team`;
- monthly limit: 100 documents;
- account preflight: HTTP 200;
- accepted commitment job: HTTP 202;
- final job state: `completed`;
- report retrieval: HTTP 200;
- extracted commitment count: 1;
- deletion: HTTP 204;
- wrong-product AI mode: HTTP 403;
- test organization removed from D1 after verification.

## Refund and cancellation coverage

Gumroad creator test purchases are deliberately omitted from the customer sales
dashboard and library, so the provider-side refund button cannot be exercised on
these test transactions. No real charge or refund was attempted.

The production implementation is nevertheless covered by regression tests for:

- first-paid date tracking;
- two-job eligibility;
- third-job disqualification;
- evidence-pack disqualification;
- administrator refund eligibility;
- immediate deactivation after an approved refund;
- scheduled cancellation retaining access; and
- explicit subscription end removing access.

## Account and entitlement isolation

The AI and ESG activations issued product-specific keys (`ai_live_` and
`esg_live_`). Each key was accepted only for its own product modes and rejected
the other product's mode with HTTP 403 before upload.

## Cleanup

The two named test organizations, API keys, audit jobs and founding-seat row
were deleted from production D1 after verification. The pre-migration D1 export
remains available privately as a recovery point.
