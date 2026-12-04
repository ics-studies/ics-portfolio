# Commercial deployment

Status updated: 2026-12-04

Release 0.7.0 adds Review, Monitor and Exit Assurance plus the MIT-Arbiter
governance module. The API and remote MCP Workers, the shared runtime container
and the five-product acceptance evidence passed the authorized production
release gates on 2026-12-04.

## Current state

The renamed ESG Commitment Audit service is deployed on Cloudflare:

- Worker and HTTPS API:
  `https://esg-commitment-audit-api.franka328162810.workers.dev`
- D1: `esg-commitment-audit-db`
  (`dd13954a-aebc-4434-ae0f-45c6ea31fa30`)
- Queue: `esg-commitment-audit-jobs`
- Dead-letter queue: `esg-commitment-audit-jobs-dlq`
- Private R2 bucket: `esg-commitment-audit-reports`
- Container application: `esg-commitment-audit-api-auditcontainer`
- Runtime image: `0.7.0-release-2026-12-04-final`
- API Worker version: `5cc34134-5621-4aba-8645-a8f553827bba`
- Remote MCP Worker version: `906bdaf5-2e4d-43be-904c-ae3789c59f25`
- Health reports release: `0.7.0`
- Previous API version retained for rollback:
  `df59cae3-b58c-4b80-8ac4-852fd34eb6dc`
- Previous remote MCP version retained for rollback:
  `9782f2c6-af91-4d4a-a31a-dd340cf1ffd4`

The release-specific acceptance, migration and post-deployment checks are
recorded in `docs/RELEASE_CHECK_V070.md`.

The previous Worker name remains as a 308 redirect to the new Worker. The
previous Worker versions remain as the immediate rollback path. D1 migration
`0007_governance_scope.sql` was applied after a fresh export whose SHA-256 is
`c582ff3b3be36f45c8d19ab9a783f026b3ed161749318861815beb676e110ae4`.

The new deployment passes public page and health checks plus a three-document
TXT, DOCX and PDF end-to-end container test. The old v0.3.1 production test
records remain historical evidence for the pre-rename service.

The hosted AI Alignment Revisability Audit adds `ai-revisability` and
`evidence-pack` modes. The AI product has a separate `ai-founding-team` plan,
`ai_live_` API keys, and a server-enforced cap of 20 customer organizations.
General document review returns 28 checks; each industry profile returns 30.
ESG plans expose only `commitment` and `recursive-freedom`; requests for either
AI-specific mode are rejected with HTTP `403`.

The Gumroad product is published at:

```text
https://icsstudies.gumroad.com/l/esg-commitment-audit
```

The separate AI product is:

```text
https://icsstudies.gumroad.com/l/ai-alignment-revisability-audit
Gumroad product ID: ujjRmU0PfrT-Gxq4UMN7Hw==
```

Gumroad first published the ESG product on 2026-11-22. Its owner-only test
purchase completed without a charge and activated successfully.

The AI product was published on 2026-11-24. A Gumroad License key block was
added to its content page, and a second owner-only test purchase verified the
complete path without a charge: Gumroad license -> `/ai-revisability-audit/activate`
-> `ai-founding-team` organization -> `ai_live_` key -> a completed 28-check
production audit. The test organization, key hash, reports and reserved founding
seat were then removed.

The English legal pages have completed an internal documentary review recorded
in `docs/LEGAL_TEXT_REVIEW_2026-11-26.md`; independent counsel has not reviewed
them. The reviewed source was deployed on 2026-11-27 as part of the
founding-customer release. GitHub Actions probes public availability every 15
minutes, and the alert route was exercised with a controlled production-health
incident before release.

## Public endpoints

```text
GET    /
GET    /activate
GET    /ai-revisability-audit/activate
GET    /workspace
GET    /ai-revisability-audit
GET    /ai-revisability-audit/sample
GET    /esg-commitment-audit
GET    /cre-os
GET    /ds-eos
GET    /fcp-stack
GET    /recursive-freedom
GET    /recursive-freedom/sample
GET    /privacy
GET    /terms
GET    /v1/health
POST   /v1/audits
GET    /v1/audits/{job_id}
GET    /v1/audits/{job_id}/report
DELETE /v1/audits/{job_id}
GET    /v1/account
POST   /v1/billing/gumroad/redeem
POST   /v1/billing/checkout
POST   /v1/billing/stripe-webhook
POST   /v1/billing/webhook
POST   /v1/admin/organizations
GET    /v1/admin/organizations/{organization_id}/refund-eligibility
POST   /v1/admin/organizations/{organization_id}/deactivate
POST   /v1/admin/audits/{job_id}/stop
```

All tenant endpoints require `Authorization: Bearer <API key>`. Admin endpoints
require `X-ESG-Admin-Token`.

`POST /v1/audits` accepts `X-ESG-Mode: commitment`,
`recursive-freedom`, `ai-revisability`, or `evidence-pack`. AI Revisability also
accepts `X-ESG-Profile` and stores it in the job record. ESG plans can invoke the
ESG modes; AI plans can invoke `ai-revisability` and `evidence-pack`. The two
`/recursive-freedom` pages redirect to the new canonical product routes.

## Data handling

- API keys are returned once and stored as SHA-256 hashes.
- D1 contains organizations, key hashes, job metadata, and billing event IDs.
- R2 contains source uploads only while a job is being processed and completed
  report JSON afterward.
- Original uploads are deleted after success or final failure.
- Reports expire after seven days.
- Gumroad license keys are verified with Gumroad, encrypted with AES-GCM before
  being stored in D1, and never returned by an API endpoint.
- Terminal job metadata is deleted after 180 days.
- An R2 lifecycle rule expires any remaining `orgs/` object after 30 days and
  aborts incomplete multipart uploads after one day.
- Reports are private and are served only through a tenant-authenticated API.

The 180-day metadata retention is a policy target implemented by the daily cron.
The current deployment has less than 180 days of production data, so no
production-age deletion event has yet been observed.

## Plans

| Plan | Monthly documents |
|---|---:|
| `trial` | 5 |
| `starter` | 25 |
| `founding-team` | 100 |
| `ai-founding-team` | 100 |
| `pro` | 150 |
| `enterprise` | 10,000 |

Pricing, tax presentation and checkout are handled through Gumroad for the
current paid pilot. Refund assistance and customer support use
`members@ics-studies.org`. ESG Commitment Audit is `$29/month`; AI Alignment
Revisability Audit is `$99/month`. Each is capped at the first 20 customer
organizations. A policy document may contain at most 100 pages and 50 MB. An AI
evidence-pack ZIP may be at most 100 MB compressed and 200 MB uncompressed.

The first paid subscription includes a 14-day fair-use refund guarantee when no
more than two non-failed audit jobs have been accepted and no evidence-pack
review has started. Acceptance of a third non-failed job ends refund
eligibility. The service exposes owner-only refund-eligibility and immediate
deactivation endpoints for operator use.

## Required secrets

| Name | Current state | Purpose |
|---|---|---|
| `ESG_ADMIN_TOKEN` | configured | Provision organizations and stop audit containers |
| `ESG_INTERNAL_TOKEN` | configured | Worker-to-container authentication |
| `ESG_GUMROAD_ENCRYPTION_KEY` | configured | AES-GCM protection for stored Gumroad license keys |
| `ESG_STRIPE_WEBHOOK_SECRET` | blocked | Verify native Stripe webhooks |
| `STRIPE_SECRET_KEY` | blocked | Create Stripe Checkout Sessions |
| `STRIPE_PRICE_STARTER` | blocked | Starter subscription Price ID |
| `STRIPE_PRICE_PRO` | blocked | Pro subscription Price ID |

Never commit `.dev.vars`, local service records, API keys, Stripe credentials,
or exported customer reports.

Set secrets with:

```powershell
wrangler secret put ESG_GUMROAD_ENCRYPTION_KEY
wrangler secret put ESG_STRIPE_WEBHOOK_SECRET
wrangler secret put STRIPE_SECRET_KEY
wrangler secret put STRIPE_PRICE_STARTER
wrangler secret put STRIPE_PRICE_PRO
```

## Gumroad activation

The production checkout route is Gumroad, not Stripe. The product content page
must contain Gumroad's **License key** block and must not enable multi-seat
licensing for the one-organization plan. A successful purchase then issues a
Gumroad license key. The customer enters an ESG key at `/activate` or
an AI key at `/ai-revisability-audit/activate`; the Worker calls Gumroad's
license verification API with
`increment_uses_count=false`, rejects refunds, disputes, chargebacks, ended
memberships and finally failed renewals, and then creates:

- one `founding-team` or `ai-founding-team` organization;
- one 100-document monthly quota;
- one shared `esg_live_` or `ai_live_` API key displayed only once;
- for the AI product, one immutable founding-seat number from 1 to 20.

A license hash and encrypted license value are stored in D1 to prevent reuse
and support ongoing status checks. The billing scheduler runs every 15 minutes
and rotates through the oldest-checked Gumroad memberships, at least 20 per run.
If renewal is cancelled, the organization remains active until Gumroad reports
that the paid subscription has ended.
Daily maintenance retains reports for seven days and removes terminal job
metadata after 180 days.

Before publishing a Gumroad listing, use Gumroad's logged-in test-purchase flow.
Do not enter real card data or attempt a charged self-purchase. Confirm that the
product's public payload contains `is_licensed: true`, complete the test
purchase, retrieve the generated license key from the purchase page, activate
it through the matching endpoint, and verify the plan, 100-job monthly limit,
API-key prefix and mode isolation.

An owner test membership can continue to occupy one Gumroad active-supporter
slot until its scheduled end even after cancellation. During that temporary
period, the Gumroad maximum may be set one above the public founding cap. The
D1 `founding_seats` guard remains authoritative and will not admit more than 20
real AI organizations. Reduce the Gumroad maximum to 20 after the test
membership no longer occupies a slot.

## Legacy Stripe path

The code at `POST /v1/billing/checkout` can create a subscription Checkout
Session for an authenticated organization. It is retained as an optional future
route and returns `503` until fully configured. It is not used by the current
Gumroad pilot.

Activation still requires the account owner to complete:

1. Stripe identity and business verification.
2. Tax and payout details.
3. Starter and Pro recurring products/prices.
4. A webhook endpoint pointing to
   `POST /v1/billing/stripe-webhook`.
5. Webhook events for checkout and subscription lifecycle.
6. Test-mode checkout, cancellation, upgrade/downgrade, and refund tests.
7. Switching to live credentials only after the test-mode matrix passes.

Checkout metadata must carry `organization_id` and `plan`. The Worker also
copies those values into subscription metadata so cancellation events retain
the tenant association.

## Provider-neutral billing events

`POST /v1/billing/webhook` accepts a signed JSON body containing
`organization_id`, `plan`, and `event`.

| Event | Entitlement action |
|---|---|
| `subscription.activated` | Activate the plan |
| `subscription.updated` | Keep the plan active and refresh status |
| `subscription.cancelled` | Stop future renewal; keep access through the paid period |
| `subscription.ended` | Deactivate after the paid period |

The generic provider must emit `subscription.ended` when access actually
expires. It must not reuse `subscription.cancelled` for immediate termination.

## Deployment

```powershell
cd cloudflare
npm ci
npx wrangler types
npx tsc --noEmit
npx wrangler deploy --dry-run
npx wrangler deploy
```

The current `wrangler.jsonc` points to the prebuilt Cloudflare Registry image.
For a normal application-only update, build a child image or rebuild from the
repository Dockerfile, publish a new immutable tag, update `wrangler.jsonc`, and
deploy. Do not overwrite a production image tag without a rollout plan.

## Backup and recovery

Cloudflare D1 includes Time Travel for the paid retention window. In addition,
run an export before schema changes and at least weekly:

```powershell
npx wrangler d1 export esg-commitment-audit-db --remote --output backup.sql
```

Recovery drill performed on 2026-11-22:

- D1 export downloaded successfully.
- SQL imported into a new local SQLite database.
- The restored database contained all expected tables and rows.
- Export size: 13,437 bytes at test time.
- Integrity check: `ok`.
- Restored rows: 4 organizations, 3 API keys, 13 audit jobs, 0 billing events.

A second D1 export was made immediately before the v0.3.0 `audit_mode`
migration. It is stored only in the Git-ignored local private backup directory:

- export size: 16,370 bytes;
- SHA-256: `F4D27B085D4A6F9D89A095C055A9479EBEA91D37A13C6E0EEF7042F7E3F37D4B`;
- migration applied successfully after export;
- all 16 pre-existing jobs were backfilled to `commitment`.

Store production exports in encrypted private storage, restrict access, and
test a restore into a separate D1 database before relying on the backup.

## Monitoring

Workers Logs and Container logs are enabled at 100% sampling.

```powershell
npx wrangler tail --status error
```

`.github/workflows/production-health.yml` probes `/v1/health` and `/activate`
every 15 minutes and fails the GitHub job when either endpoint is unavailable.
A failed scheduled job is visible in the repository's Actions page and can
trigger the repository owner's GitHub notification settings. Before or
immediately after the first paid customer, also configure:

- HTTPS uptime checks for `/v1/health`;
- Worker 5xx and Queue/DLQ alerts;
- elevated container startup failure alerts;
- D1 and R2 error-rate alerts;
- a notification channel that is tested end to end.

The initial 403 produced by a Python default User-Agent showed that Cloudflare
edge automation rules can affect machine clients. Maintain an explicit product
User-Agent and a compatibility smoke test for every supported SDK.

## Validation record

The final load check on 2026-11-21 produced:

| Check | Result |
|---|---:|
| Health requests | 30/30 successful |
| Health p50 | 848.07 ms |
| Health p95 | 1,930.93 ms |
| Concurrent audits | 3/3 successful |
| Audit end-to-end p50 | 17,733.22 ms |
| Audit end-to-end p95 | 23,854.35 ms |

The first concurrency run had only 2/3 successes because two idle containers
occupied `max_instances=2` for five minutes. The runtime was corrected to use
four maximum instances and a 60-second inactivity timeout. The repeated run
passed 3/3.

Additional checks:

- AI policy mode returned ten checks with a decoded source filename;
- both modes consumed exactly one quota unit each;
- a 101-page PDF in the new mode was rejected with `413` and refunded;
- cross-tenant access to the new mode job returned `404`;
- temporary production-test organizations and keys were removed after the run;
- 101-page synthetic PDF was rejected with the explicit 100-page limit and
  refunded its quota unit.
- A synthetic text-layer PDF completed, returned a report, and consumed exactly
  one quota unit.
- malformed PDF returned a clean container `400` on the first attempt;
- the failed job refunded its quota unit;
- cross-tenant report access and deletion returned `404`;
- completed report retrieval returned `200` with evidence;
- the source object was removed from R2 after successful processing;
- completed report deletion returned `204` and removed the object.

## AI Alignment Revisability Audit validation

The `0.6.0` hosted release passed end-to-end tests for the general and
insurance profiles on 2026-11-23. General mode returned 28 checks and insurance
mode returned 30 checks. This proves the hosted path and profile persistence,
not rule accuracy or scientific validation.

Version `0.6.1` is a release-engineering and marketing-asset correction. It
corrects the ESG Gumroad cover and thumbnail, repairs GitHub CI, and updates
release metadata without changing the audit rules or container runtime.

Version `0.6.2` separates the public presentation of the AI and ESG products.
The AI Alignment Revisability Audit is listed first, both plugin packages carry
their own cover and thumbnail, and the public catalog, offers API and workbench
default to the AI-first order. Audit rules and report formats are unchanged.

Version `0.6.3` hardened ESG extraction and evidence aggregation. It added
geometric table reconstruction, historical and progress-statement filtering,
scope-aware duplicate handling, target-year recovery and same-page
commitment-level evidence. The report schema remains unchanged.

Version `0.6.4` upgrades the AI document methodology to
`RFP-AI-revisability-document-v0.3.0`. It adds document-type classification,
section-aware evidence roles, low-information filtering and a frozen
multi-format gate covering formal policies, a governance framework and two
model cards. ESG extraction, prices, quotas, seats and refund terms are
unchanged.

## Legacy Recursive Freedom validation

The v0.2 AI-policy rule set was tested against five public policies or
governance documents:

- OpenAI Usage Policies;
- Anthropic Usage Policy;
- Google Generative AI Prohibited Use Policy;
- Anthropic Responsible Scaling Policy;
- Google DeepMind's introduction to the Frontier Safety Framework.

The development benchmark contains 50 check-level decisions. The current rules
and Codex-assisted written adjudication agree on all 50. Nineteen checks were
expected to be present or partial; all 19 were detected, with zero recorded
false positives and zero recorded false negatives in this development set.

This is not independent external validation. The rules were refined after
reviewing initial false positives, so the benchmark is not a fully held-out
test. The public product page and `docs/RECURSIVE_FREEDOM_AUDIT.md` state that
limitation.

## Cost basis

Cloudflare pricing checked 2026-11-13:

- Workers Paid: USD 5 per month.
- `standard-1`: 0.5 vCPU, 4 GiB memory, 8 GB disk.
- Included monthly: 25 GiB-hours memory, 375 vCPU-minutes, and 200 GB-hours
  disk.
- Additional memory: USD 0.0000025 per GiB-second.
- Additional active CPU: USD 0.000020 per vCPU-second.
- Additional disk: USD 0.00000007 per GB-second.
- APAC container egress: USD 0.04 per GB after the included allotment.

For a small job that keeps a `standard-1` instance active for a conservative
90 seconds and uses the full 0.5 vCPU, the upper-bound container compute charge
is approximately USD 0.0018 before monthly included usage. CPU is billed only
while active, so the normal charge should be lower. This estimate excludes
Workers, D1, R2, Queue, logs, and payment fees.

The memory allowance alone covers roughly 250 conservative 90-second runs per
month. Recalculate after observing larger real reports; page count, OCR, and
document complexity can move CPU and duration materially.

## Remaining launch risks

- Obtain jurisdiction-specific lawyer and tax review of the revised privacy,
  terms, refund and data-processing language; also verify that the live Gumroad
  listing uses the same seller identity and refund wording.
- Configure and test external alerts.
- Authenticate the separate `cf` billing CLI with Billing Edit permission and
  verify the Workers spend policy. A Workers limit does not cap Containers,
  Durable Objects, D1, R2, Queues, or other separately billed products.
- Test representative 50-100 page Chinese and English PDFs at expected peak
  concurrency.
- Obtain an independent evaluation if customers require assurance-grade
  validation rather than single-reviewer internal validation.

## Claims boundary

The service audits written commitment structure and evidence traceability. It
does not determine whether a company is truthful, greenwashing, compliant,
assured, or performing well. Do not market it as legal advice, audit assurance,
certification, investment advice, or proof of misconduct.
