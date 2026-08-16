# Release Checklist

Every item below MUST be explicitly addressed (checked, or waived-with-reason per
`security-waivers.yml`) before a release is promoted to production (FR-014). This is enforced as
a required manual-approval step (`checklist-gate` job, GitHub Environment
`production-release-checklist`) in [`.github/workflows/release.yml`](../../.github/workflows/release.yml)
— publication to ghcr.io cannot proceed until a human reviewer approves this environment.

## Before tagging

- [ ] **Migration reversibility classified.** Every Alembic migration introduced since the last
      release is classified as **reversible** (has a working `downgrade()`) or **irreversible**
      (e.g., a destructive column/table drop). List them here or link to the PR(s) that classify
      them.
- [ ] **Irreversible migrations have their rollback substitute confirmed.** For any irreversible
      migration: the pre-promotion backup step below is treated as the rollback path (the schema/
      data change cannot be undone in place, so the backup taken immediately before promotion is
      what makes rollback possible at all) — CHK005.

## Immediately before promotion

- [ ] **Backup taken immediately before promotion.** Run the full drill in
      [`BACKUP-RESTORE-RUNBOOK.md`](BACKUP-RESTORE-RUNBOOK.md) (RustFS first, then PostgreSQL)
      against the production instance, right before promoting this release. Record the backup
      artifact location/timestamp here.
- [ ] **Security scans passed or waived.** `security-scan.yml`'s dependency/secret/container scan
      jobs (invoked by `release.yml`) show zero unwaived critical findings. Any waiver used is
      listed with its `finding_id` and reason (from `security-waivers.yml`).
- [ ] **Waiver expiry review.** Any waiver applied with **no** `expires_at` is flagged by
      `check_scan_findings.py`'s "RE-REVIEW NEEDED" output — confirm each such waiver is still
      warranted, not just carried forward unreviewed (FR-013).

## Promotion

- [ ] **Release tagged and images published.** `vMAJOR.MINOR.PATCH` tag pushed; `api`/`worker`/
      `web` images published to `ghcr.io/<org>/agenith-{api,worker,web}:vX.Y.Z` (FR-011).
- [ ] **Production Compose updated to the new tag.** `docker-compose.prod.yml` (or the environment's
      override) references the exact new version — never `latest` (SC-003).
- [ ] **Migration job completed successfully** before the new `api`/`worker` containers began
      serving traffic (FR-003) — confirm the migration job's exit code and logs.

## After deploy

- [ ] **Post-deploy health verification.** `GET /health/live` and `GET /health/ready` return
      healthy on the newly deployed instance (FR-016).
- [ ] **Rollback plan confirmed available.** [`ROLLBACK-PROCEDURE.md`](ROLLBACK-PROCEDURE.md) has
      been reviewed and the previous version's image tag is confirmed still available in ghcr.io
      (FR-015) — confirmed BEFORE promotion, not discovered as a gap only if something goes wrong.

## Sign-off

| Item | Status | Notes |
|---|---|---|
| Migration reversibility classified | | |
| Pre-promotion backup taken | | |
| Security scans passed/waived | | |
| Waiver expiry reviewed | | |
| Images published | | |
| Compose updated to new tag | | |
| Migration job completed | | |
| Post-deploy health verified | | |
| Rollback plan confirmed | | |

Reviewer: ______________________  Date: ______________________
