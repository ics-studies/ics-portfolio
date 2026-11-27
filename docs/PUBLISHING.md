# Publishing to GitHub

The repository is prepared for the public GitHub repository
`ics-studies/ics-portfolio`.

## Before publishing

1. Confirm `git status --short --ignored`.
2. Confirm the following paths remain ignored:
   - `_audit_inputs/`
   - `_audit_inputs_utf8/`
   - `_audit_reports/`
   - `audit-output/`
   - `dist*/`
   - `.esg-commitment-audit-service/`
3. Confirm no unpublished manuscript, customer report, API key, or credential is
   present in the tracked files.
4. Review `LICENSE`, `NOTICE`, `README.md`, and `docs/RELEASE_CHECK.md`.

## Create the first commit

Run from the repository root after reviewing the exact file list:

```powershell
git add .codex-plugin .env.example .github .gitignore .mcp.json CHANGELOG.md LICENSE NOTICE README.md assets docs examples formalizations pyproject.toml skills src tests validation
git status --short
git commit -m "release: ESG commitment audit workbench v0.2.0"
```

Do not use `git add .` until the ignored-path check above has passed.

## Add the GitHub remote

Create or use the public repository `ics-portfolio` under `ics-studies`, then:

```powershell
git remote add origin https://github.com/ics-studies/ics-portfolio.git
git push -u origin master
```

Do not create a README, LICENSE, or `.gitignore` in GitHub's new-repository
screen because those files already exist locally.

## Publishing boundary

The source code and reference rules are Apache 2.0. Academic use remains free.
Future formalizations under `formalizations/` are intended for CC BY-SA 4.0.
Commercial hosted operation, support, private deployment, certifications, and
enterprise integration remain separate paid services.

The public Codex marketplace contains two self-contained plugin packages under
`plugins/esg-commitment-audit` and
`plugins/ai-alignment-revisability-audit`. Confirm that both manifests, MCP
configurations, skills, icons and the synchronized shared core are included
before marketplace submission.
