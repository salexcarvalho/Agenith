# Security Architecture Baseline

## Threat boundaries

- browser/mobile client is untrusted;
- API enforces all authorization;
- external providers are untrusted network dependencies;
- AI output is untrusted content;
- uploaded files are untrusted;
- project context from one tenant/project must not contaminate another.

## Required controls

### Identity
- modern password hashing;
- verified reset tokens with expiration/single use;
- session revocation;
- rate limiting and brute-force protection;
- secure cookie/token transport strategy.

### Authorization
- capability-based RBAC evaluation;
- project membership checks at every protected use case;
- negative-path tests;
- deny by default.

### Secrets
- provider credentials encrypted at rest;
- secret values masked after creation;
- no secrets in logs, URLs, client bundles, repositories or audit payloads.

### AI
- project scope enforced before prompt construction;
- prompt injection treated as untrusted data, especially imported GitHub/content;
- model cannot approve its own sensitive action;
- tools/adapters allowlisted per agent/skill;
- outbound context minimization.

### Storage
- private objects by default;
- authorization before presigned URL generation;
- upload validation and size limits;
- content-disposition controls.

### Web/API
- strict CORS allowlist;
- secure response headers;
- CSRF protection if cookies are used for authenticated mutation;
- request size limits;
- standardized validation errors without stack leakage.

### Supply chain
- lock dependencies;
- dependency scanning;
- secret scanning;
- container scanning before production releases.

Implemented (feature 022) in [`.github/workflows/security-scan.yml`](../../.github/workflows/security-scan.yml):
`pip-audit` (Python), `npm audit` (web + mobile), a gitleaks-class secret scanner, and a
Trivy-class container scanner against built release images. A known-critical finding in any of
the three blocks release promotion (`.github/workflows/release.yml`'s `scan` job) unless an
explicit, recorded waiver exists.

**Waiver procedure**: a finding is never silently bypassed. An override requires an entry in
[`security-waivers.yml`](../../security-waivers.yml) (checked into the repository, reviewed via
the same PR process as any other change) — `finding_id`, `reason`, `approved_by`, and an optional
`expires_at`. A waiver with no expiry is flagged for periodic re-review in
[`docs/operations/RELEASE-CHECKLIST.md`](../operations/RELEASE-CHECKLIST.md) rather than being
allowed to silently persist unreviewed indefinitely. See
[`scripts/ci/check_scan_findings.py`](../../scripts/ci/check_scan_findings.py) for exactly how
each scan type's own severity taxonomy is applied.

### Backup & recovery

PostgreSQL and RustFS are backed up per
[`docs/operations/BACKUP-RESTORE-RUNBOOK.md`](../operations/BACKUP-RESTORE-RUNBOOK.md); every
restore is verified (row counts + representative entity spot-check), never assumed correct merely
because the restore command exited 0. Redis is explicitly **not** a backup target — it holds no
durable application data ("Redis is not a source of truth") and is rebuildable from
PostgreSQL/application state after any loss.
