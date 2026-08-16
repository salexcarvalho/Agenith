# Contracts: Hardening, Backup & Release

These are operational script/workflow contracts, not product API endpoints (this feature has no
HTTP-facing surface — Constitution V's API-first principle applies to product-facing contracts,
N/A here per plan.md's Constitution Check).

## `scripts/backup/backup_postgres.sh`

**Invocation**: `backup_postgres.sh <output_path>`

**Behavior**: Produces a `pg_dump -Fc` (custom format) artifact at `<output_path>` against
`$DATABASE_URL` (reuses 001's existing `config.py` env var convention). Exits non-zero on failure —
never produces a partial/truncated artifact silently (FR-005).

## `scripts/restore/restore_postgres.sh`

**Invocation**: `restore_postgres.sh <backup_path> <target_database_url>`

**Behavior**: Restores the artifact at `<backup_path>` into the database at
`<target_database_url>` via `pg_restore`. Refuses to run against a database that already contains
Agenith schema/data unless an explicit `--force` flag is passed (safety guard against accidental
overwrite) (FR-006).

## `scripts/restore/verify_restore.sh`

**Invocation**: `verify_restore.sh <source_database_url> <restored_database_url>`

**Behavior**: Runs a representative comparison (row counts per table at minimum; documented in
`BACKUP-RESTORE-RUNBOOK.md` for exactly which comparisons are performed) between source and
restored databases, exits non-zero if any comparison fails (FR-009).

## `scripts/backup/backup_rustfs.sh` / `scripts/restore/restore_rustfs.sh`

**Invocation**: `backup_rustfs.sh <output_dir>` / `restore_rustfs.sh <backup_dir> <target_endpoint>`

**Behavior**: S3-compatible sync (research.md Decision 2) between RustFS's endpoint and a local/
external backup destination, and the reverse for restore (FR-007).

## `.github/workflows/security-scan.yml`

**Trigger**: `pull_request`, `push` to `main`/`develop` (extends existing `ci.yml` trigger pattern),
and as a required step within `release.yml`.

**Behavior**: Runs dependency scan (`pip-audit`, `npm audit`), secret scan, and container scan
(against built images) in parallel jobs. Reads `security-waivers.yml` (data-model.md) — a finding
matching a non-expired waiver entry is reported but does not fail the job; any other known-critical
finding fails the job (FR-012, FR-013).

**Output**: A scan-results summary artifact consumed by `release.yml`'s promotion gate.

## `.github/workflows/release.yml`

**Trigger**: push of a tag matching `v*.*.*` (research.md Decision 4).

**Behavior**: Builds `api`/`worker`/`web` images, tags them with the pushed tag's exact version,
invokes `security-scan.yml`'s checks against the built images, and — only if scans pass (or all
findings are waived) — publishes the images to `ghcr.io/<org>/agenith-{api,worker,web}:vX.Y.Z`
(FR-011, FR-012). Creates a corresponding GitHub Release entry referencing the published images
(research.md Decision 4).

**Gate**: Publication is blocked if any required release-checklist item
(`docs/operations/RELEASE-CHECKLIST.md`) is unaddressed — implemented as a required manual approval
step in the workflow (a human confirms the checklist, per Constitution II) (FR-014).

## Production Compose activation

**Command**: `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d` (unchanged invocation
pattern, extended file content per FR-002/FR-003/FR-004).

**Required environment**: image tags MUST reference a specific `vX.Y.Z` (never `latest` or
unpinned) in production `docker-compose.prod.yml` service definitions (FR-011, SC-003).
