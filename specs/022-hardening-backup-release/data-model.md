# Data Model: Hardening, Backup & Release

## No new persisted (PostgreSQL) entities

This feature operates on the database as a whole (backup/restore) and on the release/deployment
process — it does not add application domain data. No Alembic migration.

## Conceptual (non-persisted / file-based) shapes

### ReleaseArtifact (conceptual — represented by a git tag + published images + workflow run record)

| Field | Type | Notes |
|---|---|---|
| version | string (SemVer, e.g. `v1.4.2`) | The git tag; source of truth for the version identity (research.md Decision 4). |
| images | `{api, worker, web}` → ghcr.io image reference | Each tagged identically to `version` (FR-011). |
| scan_results | `{dependency, secret, container}` → pass/fail + finding list | Produced by `security-scan.yml`, gates promotion (FR-012). |
| waivers_applied | list of waiver IDs (see below) | Empty unless a documented override was used (FR-013). |
| checklist_completed_at | timestamp | Set when `RELEASE-CHECKLIST.md`'s items are all explicitly addressed (FR-014). |

### BackupArtifact (conceptual — a file produced by `scripts/backup/*.sh`, stored externally to the application)

| Field | Type | Notes |
|---|---|---|
| type | enum(`postgres`, `rustfs`) | Which store this artifact backs up (FR-005, FR-007). |
| created_at | timestamp | When the backup was taken. |
| consistency_note | string | For `postgres`: confirms transactionally-consistent snapshot (Decision 1). For cross-store drills: documents the Postgres/RustFS timing boundary (FR-010). |
| verified | boolean | Whether `verify_restore.sh` has confirmed this artifact restores correctly (FR-009) — not assumed true merely because the backup command exited 0. |

### SecurityWaiver (file-based — `security-waivers.yml`, checked into the repository)

| Field | Type | Notes |
|---|---|---|
| finding_id | string | Identifier from the scanning tool's own output (e.g., a CVE ID). |
| reason | string | Why this finding is accepted/false-positive (FR-013). |
| approved_by | string | Recorded approver — a human, per Constitution II. |
| expires_at | date, nullable | Optional expiry forcing re-review; unset means indefinite (documented explicitly if used). |

## Relationships

```text
git tag (vX.Y.Z) ──triggers──> release.yml ──produces──> ReleaseArtifact
ReleaseArtifact ──gated by──> scan_results (from security-scan.yml)
scan_results ──may be overridden by──> SecurityWaiver (security-waivers.yml, checked in)
ReleaseArtifact ──requires──> checklist_completed_at (RELEASE-CHECKLIST.md)
BackupArtifact(postgres) + BackupArtifact(rustfs) ──together restore──> a full application state
```

No new domain entities, no new repository, no new migration — this feature's "data model" is a set
of file-based/CI-produced records (git tags, published images, a checked-in waiver file, backup
artifacts on operator-managed storage), consistent with plan.md's Project Structure decision to add
no `apps/api/src/agenith/` module.
