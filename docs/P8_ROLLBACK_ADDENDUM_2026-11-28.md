# P8 Production Deployment and Rollback Addendum

Date: 2026-11-28

## Deployment target

- Cloudflare account: `aa7d0faa102dcea2d358907bbf96b7ec`
- API Worker: `esg-commitment-audit-api`
- Remote MCP Worker: `esg-commitment-audit-mcp`
- Production URL: `https://esg-commitment-audit-api.franka328162810.workers.dev`
- Current API Worker version: `b60a8185-cbfd-4eeb-862c-b0e3a2dcc348`
- Previous API Worker version: `a40964be-d142-4732-b898-2ee669c05d89`
- Current MCP Worker version: `53da401a-4e1b-4faa-b1c1-ae9934164e69`
- Container image: `0.6.3-release-2026-11-28`
- Previous container image retained for rollback:
  `0.6.2-release-2026-11-27`

The production dry-runs passed before deployment. The release changes ESG
extraction and evidence aggregation, shared runtime version metadata, plugin
packages and the coordinated container image. It does not change the D1
schema, R2 policy, Queue topology, secrets, Gumroad product IDs, prices,
quotas, seats or refund terms.

## Rollback

Rollback is available through the existing Worker version history:

```powershell
cd cloudflare
npx wrangler rollback a40964be-d142-4732-b898-2ee669c05d89
```

Rollback owner: Xue Zhi Xin (ICS-TEC).

## Post-deployment checks

The public portfolio, workbench, activation routes, ESG, CRE-OS, DS-EOS and
FCP-Stack pages returned HTTP 200. Health returned version `0.6.3`; offers kept
the existing US$99 and US$29 plans, 100-job monthly limits and 20-organisation
founding caps. Remote MCP initialization returned version `0.6.3`.
