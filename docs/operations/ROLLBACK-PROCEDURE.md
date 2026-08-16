# Rollback Procedure

Allows redeploying the previous known-good versioned image without a new build (FR-015).

## 1. Identify the previous known-good version

The previous release's git tag (`vX.Y.Z-1` or whichever tag was last known-good) and its images —
already published to ghcr.io, no rebuild required (that is the point of versioned, immutable
images per SC-003).

## 2. Redeploy the previous image

Update the production Compose configuration (or environment file) to reference the previous
version's tag, then:

```
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

No new build — the previous image already exists in ghcr.io.

## 3. Migration reversal

Every migration MUST carry a documented reversal path or an explicit accepted-irreversibility note
(FR-015), recorded at release time in [`RELEASE-CHECKLIST.md`](RELEASE-CHECKLIST.md):

- **Reversible migration** (has a working `downgrade()`): run
  `alembic downgrade <previous-release's-revision>` as part of the rollback, restoring the schema
  to the previous release's expected shape.
- **Irreversible migration** (e.g., a destructive column/table drop): the schema/data change
  cannot be undone in place. The rollback substitute is restoring from the backup taken
  immediately before promotion (`RELEASE-CHECKLIST.md`'s pre-promotion backup step) via
  [`BACKUP-RESTORE-RUNBOOK.md`](BACKUP-RESTORE-RUNBOOK.md) — code rolls back, but the database
  itself is restored from that backup, not "downgraded".

## 4. Data written under the rolled-back release (FR-015a)

If new data was already written under the release being rolled back (new rows, new object
uploads) **before** rollback is initiated, this is an **acknowledged data-loss/data-incompatibility
risk** that this procedure does not silently assume away:

- Restoring from the pre-promotion backup discards any writes made *after* that backup was taken
  (including everything written under the now-rolled-back release).
- Redeploying the previous image *without* restoring the database (code rollback only, keeping
  current data) risks the previous release's code encountering data/schema shapes it does not
  expect, if the rolled-back release's migration changed anything the old code doesn't understand.
- **This is a case-by-case operator judgment call**, not a one-size-fits-all rule: weigh losing
  post-promotion writes (restore from backup) against the risk of the old code mishandling
  newer-shaped data (code-only rollback). Document which choice was made and why, in the incident/
  rollback record.

## 5. Post-rollback verification

- `GET /health/live` and `GET /health/ready` on the rolled-back instance.
- Spot-check that core flows (login, Project access) work against the restored/rolled-back state.
- If a database restore was performed, run
  [`scripts/restore/verify_restore.sh`](../../scripts/restore/verify_restore.sh) against a copy of
  the pre-rollback state to have a record of exactly what was lost, if anything.
