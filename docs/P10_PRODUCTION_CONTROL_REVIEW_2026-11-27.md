# P10 Production Monitoring and Incident Control

Date: 2026-11-27

Status: PASS

## Production identities

| Component | Current identity |
|---|---|
| API Worker | `esg-commitment-audit-api` |
| API version | `63692ecb-a446-41cf-8dd6-1cf54095e6fd` |
| MCP Worker | `esg-commitment-audit-mcp` |
| MCP version | `a1427bb5-b28d-4158-a978-8dfd5f8acfa2` |
| Container application | `a0388c88-a4cc-4e89-ab32-cf90acad3dcb` |
| Container tag | `0.6.2-release-2026-11-27` |
| D1 | `esg-commitment-audit-db` |
| D1 migrations | 6 applied |

## Monitoring

Cloudflare Workers observability remains enabled for request logs and errors.

The public GitHub repository runs `.github/workflows/production-health.yml`
every fifteen minutes. It checks:

- API health and D1 query;
- ESG activation page;
- workbench;
- AI product page;
- AI sample page; and
- current landing-page pricing, refund and checkout copy.

The first normal production run succeeded. A controlled failure test then:

- failed the probe as intended;
- ran the alert job successfully;
- created incident issue `ics-studies/ics-portfolio#1`;
- assigned the issue to `ics-studies-admin`; and
- was closed after delivery was verified.

## Incident responsibility

Incident owner: Xue Zhi Xin (ICS-TEC).

Support and escalation address: `members@ics-studies.org`.

Initial response target:

- four hours for confirmed availability, security, billing or data-exposure
  incidents; and
- one business day for other defects.

This is a best-effort sole-operator service, not twenty-four-hour staffed
coverage.

## Rollback

The previous verified Worker versions and rollback commands are recorded in
`docs/P8_STAGING_ROLLBACK_REVIEW_2026-11-27.md`.

Database recovery point before migration:

```text
private-backups/cloudflare/d1/esg-commitment-audit-db-2026-11-27-before-refund-policy.sql
```

SHA-256:

```text
d15366bd9793c817340257f51eb3f3fec9c0cc2ebc1f2f85a52fd1c4361e2867
```

## Post-release review

Required review checkpoints:

1. 2026-12-04: first-week activation, audit, support, refund and provider
   reconciliation.
2. 2026-12-27: first-month reliability, customer validation, conversion,
   retention and cost review.
3. Each production incident: record impact, root cause, correction, evidence and
   any policy or benchmark change.

## Claim boundary

Monitoring verifies availability and selected public contracts. It does not prove
audit correctness, legal compliance, security certification or market
validation.
