# ICS Product Portfolio Project Instructions

## External Release Freeze

Effective 2026-11-25. This instruction supersedes earlier general
authorizations for external release work.

Do not perform any of the following until CRE-OS, DS-EOS and FCP-Stack are all
complete, their completion gates have been reviewed, the portfolio-wide GitHub
repository layout has been designed and approved, and the user gives a new
explicit authorization:

- push commits, tags, releases or repository metadata to GitHub;
- create, rename, archive or reorganize GitHub repositories;
- deploy or modify Cloudflare Workers, Containers, DNS, routes, secrets,
  bindings, plans, billing settings, R2/D1/Queues or production configuration;
- create, edit, publish, unpublish, reprice, relabel or otherwise change Gumroad
  products, images, descriptions, plans, license settings or checkout settings.

Read-only inspection is allowed only when needed for diagnosis and does not
authorize a subsequent write. Local development, tests, documentation,
calibration, packaging and dry runs may continue inside the workspace.

The release order is:

1. finish CRE-OS;
2. finish DS-EOS;
3. finish FCP-Stack;
4. complete the portfolio-wide GitHub layout and release plan;
5. obtain explicit user authorization before any external publication or
   production change.

## GitHub Manual Language Policy

Effective 2026-11-25. When any ICS product manual is eventually approved for
GitHub publication:

- upload only the English edition;
- keep Chinese editions, bilingual masters and Chinese review files out of
  public repositories, public packages and GitHub Release assets;
- ensure repository documentation, release notes and download bundles link to
  the English manual only;
- do not infer publication approval for an English manual merely because an
  English edition exists;
- continue to exclude products that remain internal, unfinished or unapproved.

The Chinese editions are author-review and controlled-distribution materials
unless the user later issues a separate explicit authorization.
