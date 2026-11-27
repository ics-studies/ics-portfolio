# P8 Production Deployment and Rollback Addendum

Date: 2026-11-28

## Deployment target

- Cloudflare account: `aa7d0faa102dcea2d358907bbf96b7ec`
- Worker: `esg-commitment-audit-api`
- Production URL: `https://esg-commitment-audit-api.franka328162810.workers.dev`
- New Worker version: `46a5bae8-12c3-4b18-908e-d8d97abbabc9`
- Previous verified Worker version: `63692ecb-a446-41cf-8dd6-1cf54095e6fd`

The production dry-run passed before deployment. The deployment changed the
public HTML pages and routes only. It did not change the audit API logic, D1
schema, R2 policy, Queue consumer, secrets, Gumroad product IDs or prices.

## Rollback

Rollback is available through the existing Worker version history:

```powershell
cd cloudflare
npx wrangler rollback 63692ecb-a446-41cf-8dd6-1cf54095e6fd
```

Rollback owner: Xue Zhi Xin (ICS-TEC).

## Post-deployment checks

The public portfolio, AI audit, ESG audit, CRE-OS, DS-EOS and FCP-Stack pages
returned HTTP 200. The two retired Recursive Freedom URLs returned HTTP 308 to
their canonical AI-audit routes. Health and offers endpoints returned HTTP 200.
