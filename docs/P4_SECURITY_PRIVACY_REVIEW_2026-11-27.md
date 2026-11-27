# P4 Security, Privacy and Dependency Review

Date: 2026-11-27
Status: PASS for the reviewed candidate snapshot
Owner: Codex
Candidate snapshot:
`codex-security-snapshot/v1:sha256:eae15e8f16e2066253090028d6c17edd09882d7de516eab5c14e3db9832240ba`

## Outcome

The original Standard security scan identified four Medium findings. All four
were remediated. A pre-policy verification scan reported zero findings. The
final pre-commit scan of the commercial refund and cancellation changes again
reported zero findings across eight reviewed security surfaces.

| Scan | ID | Reportable findings |
| --- | --- | ---: |
| Baseline | `a359607c-2891-40c4-ad62-e711fd9b4830` | 4 |
| First verification | `1a8bceb8-ed1b-4c95-90e6-c5d1af28e0df` | 0 |
| Original snapshot verification | `05a7ef8c-f5ea-423d-9315-e350e15e9df3` | 0 |
| Commercial-policy baseline | `92f1c402-e4ca-4434-950d-6f61cc2bcb6d` | 0 |
| Final pre-commit verification | `a7105ca4-4a29-4e57-98f6-89f11ac36c98` | 0 |

## Remediated findings

### DOCX archive expansion

DOCX files are now validated as OOXML ZIP archives before python-docx parses
them. The validator rejects unsafe paths, duplicate entries, encrypted entries,
symbolic links and excessive entries, per-file size, total uncompressed size or
compression ratio.

Runtime evidence: the built container rejected a controlled 40,759-byte
compressed DOCX trigger with HTTP 400 and
`DOCX archive contains an unsafe compression ratio.`

### Internal container authentication

Audit and evidence-pack container routes now fail closed when
`ESG_INTERNAL_TOKEN` is absent. Missing configuration returns 503, an invalid
token returns 401, and token comparison uses `hmac.compare_digest`.

Runtime evidence:

- missing configuration: 503;
- wrong token: 401;
- correct token: 200.

### Sensitive local artifacts

Generated Chrome and Edge profile directories, `cloudflare/.dev.vars`,
controlled output, review deliverables, temporary work and controlled Chinese
manual ZIP bundles are ignored. Public English manual PDFs remain addable.
Repository hygiene tests confirm sensitive generated paths are not tracked.

### Container build supply chain

The Python base image is pinned to:

```text
python:3.13-slim@sha256:7249d5587b78209a006dc4a3b5340678f84ea729239193aa559962cd8c1fce50
```

pip is pinned to 26.3, and the application wheel retains its valid canonical
filename. The reviewed local amd64 image for the commercial-policy candidate is:

```text
sha256:79d70c6cba12a8a3e722e8323cd819448bf15f23383d0c2df6cd08f7fc580c3e
```

The image contains application version 0.6.2 and pip 26.3. It is the reviewed
production image tag `0.6.2-release-2026-11-27`.

## Verification

- Python: 297 passed, 0 failed; one Starlette test-client deprecation warning.
- Plugins: 14 passed, 0 failed.
- Ruff lint: passed.
- Ruff format: 235 files passed.
- Cloudflare type generation and TypeScript check: passed.
- npm audit: 134 dependencies, 0 known vulnerabilities.
- pip-audit: the locked container dependency set and the local environment
  reported 0 known vulnerabilities; local pip is 26.3.
- Secret and release-archive checks: no tracked credentials or suspicious
  archive entries detected.
- Container health, fail-closed authentication and commitment-audit smoke
  tests: passed.
- Manual quality and PDF layout gates: passed.
- Local D1 migration: all six migrations applied; `billing_started_at` and the
  refund job index were present.

During adjacent review, Cloudflare trial provisioning was found to populate the
first-paid timestamp. The code now records `billing_started_at` only for a
non-trial plan; the final scan covers the corrected source.

The machine-readable record is
`validation/p4_security_privacy_2026-11-27.json`.

## Boundaries

P4 confirms the reviewed source, dependency and local container controls.
Production edge rate limiting, deployed container limits, live provider
behavior, backup/restore and domain rollback remain mandatory P8 checks. P4 is
not an independent assurance opinion and does not replace P9 external user
validation.
