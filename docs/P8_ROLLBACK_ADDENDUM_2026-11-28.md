# P8 Production Deployment and Rollback Addendum

Date: 2026-11-28

## Deployment target

- Cloudflare account: `aa7d0faa102dcea2d358907bbf96b7ec`
- API Worker: `esg-commitment-audit-api`
- Remote MCP Worker: `esg-commitment-audit-mcp`
- Production URL: `https://esg-commitment-audit-api.franka328162810.workers.dev`
- Current API Worker version: `20535272-a171-4065-990c-aceb7afa30c4`
- Previous API Worker version: `b60a8185-cbfd-4eeb-862c-b0e3a2dcc348`
- Current MCP Worker version: `4cefeee5-50b0-44ea-9e85-ed4d4085c7ff`
- Previous MCP Worker version: `53da401a-4e1b-4faa-b1c1-ae9934164e69`
- Container image: `0.6.4-release-2026-11-28`
- Previous container image retained for rollback:
  `0.6.3-release-2026-11-28`

The production dry-runs passed before deployment. The release changes AI
document-kind detection, evidence selection and rule grades while retaining
the shared runtime container and plugin version. It does not change the D1
schema, R2 policy, Queue topology, secrets, Gumroad product IDs, prices,
quotas, seats, ESG rules or refund terms.

## Rollback

Rollback is available through the existing Worker version history:

```powershell
cd cloudflare
npx wrangler rollback b60a8185-cbfd-4eeb-862c-b0e3a2dcc348
```

Rollback owner: Xue Zhi Xin (ICS-TEC).

## Post-deployment checks

The public portfolio, workbench, activation routes, AI, ESG, CRE-OS, DS-EOS and
FCP-Stack pages returned HTTP 200. Health returned version `0.6.4`; offers kept
the existing US$99 and US$29 plans, 100-job monthly limits and 20-organisation
founding caps. Remote MCP initialization returned version `0.6.4`. A real
hosted Meta model-card job completed with document kind `model_card`, method
`RFP-AI-revisability-document-v0.3.0` and the expected five positive findings;
the job and temporary account were then deleted or deactivated.
