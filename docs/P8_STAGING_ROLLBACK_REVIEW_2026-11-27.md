# P8 Staging, Domain and Rollback Review

Date: 2026-11-27

Status: PASS for the reviewed candidate

Candidate: `ics-portfolio-1.0.0`

## Domain and Cloudflare ownership

The authenticated Cloudflare account is
`aa7d0faa102dcea2d358907bbf96b7ec`. The active zone is:

| Zone | Zone ID | Status |
|---|---|---|
| `ics-studies.org` | `88d807d5f30afc7b276f9710a245c08c` | active |

Public DNS returns Cloudflare-proxied A and AAAA records. The custom domain
`ai.ics-studies.org` belongs to the unrelated `ics-ai-assistant` Worker and will
not be changed by this candidate.

## Production baseline

| Component | Current identity |
|---|---|
| API Worker | `esg-commitment-audit-api` |
| API version | `63692ecb-a446-41cf-8dd6-1cf54095e6fd` |
| MCP Worker | `esg-commitment-audit-mcp` |
| MCP version | `a1427bb5-b28d-4158-a978-8dfd5f8acfa2` |
| D1 | `esg-commitment-audit-db` |
| R2 | `esg-commitment-audit-reports` |
| Queue | `esg-commitment-audit-jobs` |
| DLQ | `esg-commitment-audit-jobs-dlq` |

## Build and staging equivalent

Both API and MCP Workers passed production dry-run compilation. The API bundle
is 138.03 KiB / 34.62 KiB gzip. The MCP bundle is 16.05 KiB / 4.40 KiB gzip.

The commercial-policy candidate adds no container endpoint change. Its updated
application wheel and Docker image were rebuilt locally:

| Component | Candidate identity |
|---|---|
| Registry image tag | `0.6.2-release-2026-11-27` |
| Image ID | `sha256:79d70c6cba12a8a3e722e8323cd819448bf15f23383d0c2df6cd08f7fc580c3e` |
| Wheel SHA-256 | `e17f32533e73f9bd7ffff172deb4a563799665dbf3ac55e29ca93e403efa6e68` |

The local container returned health 200, rejected a wrong internal token with
401, failed closed with 503 when no token was configured, and completed a
commitment audit with 200. The image was pushed and deployed under the owner's
approved external release.

All six D1 migrations were applied to an isolated local database. The
`billing_started_at` column and `idx_audit_jobs_org_mode_status` index were
present after migration. The same migration was later applied to production
after a fresh backup.

Windows does not support Wrangler local containers. The Worker therefore ran
locally with container emulation disabled, while the actual container image was
separately built and runtime-tested with Docker. All public pages, health and
offers returned 200. Unauthenticated account, admin and audit requests returned
401.

## Backup and restore

The production D1 export has SHA-256:

```text
d15366bd9793c817340257f51eb3f3fec9c0cc2ebc1f2f85a52fd1c4361e2867
```

It contains five applied migrations. All business tables were empty at export
time. Restoring into an isolated local D1 produced identical table and row
counts.

An isolated local R2 put/get/hash/delete drill matched the same SHA-256 on input
and output. No production R2 object was changed.

## Rollback

Rollback owner: **Xue Zhi Xin (ICS-TEC)**

API rollback command:

```powershell
npx wrangler rollback d801e10f-9af3-4b6e-9379-8346640feeb7 `
  --name esg-commitment-audit-api `
  --message "Rollback ICS Portfolio candidate" --yes
```

MCP rollback command:

```powershell
npx wrangler rollback 545796de-b41f-4e11-b78e-211ea80f3d4f `
  --config wrangler.mcp.jsonc `
  --message "Rollback ICS Portfolio MCP candidate" --yes
```

This candidate does not change DNS, routes or custom domains. A remote preview
version was not uploaded because that requires explicit approval under the
external release freeze.

## Health baseline

- `https://ics-studies.org/en/`: 200
- API `/v1/health`: 200
- MCP root: 200

The machine-readable record is
`validation/p8_staging_rollback_2026-11-27.json`.
