# Research: Hardening, Backup & Release

## Decision 1: PostgreSQL backup method — `pg_dump` (logical backup), not continuous WAL archiving

**Decision**: Use `pg_dump` (custom format, `-Fc`) for the documented backup procedure, run against
a live database — PostgreSQL's MVCC guarantees a consistent snapshot for the duration of the dump
without requiring a write freeze.

**Rationale**: Satisfies FR-005's consistency requirement (Edge Cases) without operational
complexity — `pg_dump` is the standard, well-understood tool for exactly this scenario and requires
no additional standing infrastructure (a WAL archiving setup needs a continuously running archiver
process and more storage planning). For self-hosted deployments at Agenith's expected scale
(Constitution XV's self-hosting-friendly framing, non-goals excluding "zero-downtime multi-region
platform"), this is the appropriate complexity level.

**Alternatives considered**:
- *Continuous WAL archiving + base backups (point-in-time recovery)*: rejected for this feature's
  initial scope — provides finer recovery granularity (recover to any point in time, not just the
  last backup) but requires standing infrastructure and more operator sophistication; PRD/
  DEPLOYMENT.md's "backup/restore runbook" goal does not call for PITR specifically. Documented in
  the runbook as a future enhancement path, not built here.
- *`docker exec` + raw `pg_dumpall`*: rejected — `pg_dumpall` lacks `pg_dump`'s custom-format
  parallel restore capability and per-object selectivity; `pg_dump` against the single Agenith
  database is sufficient since there is one logical database, not a multi-database cluster to
  capture.

## Decision 2: RustFS/object backup — S3-compatible sync, not RustFS-native tooling

**Decision**: Back up RustFS objects via an S3-compatible sync tool (e.g., `rclone` or `aws s3 sync`
pointed at RustFS's S3-compatible endpoint) rather than a RustFS-specific backup mechanism.

**Rationale**: Constitution XIX ("RustFS must be accessed through an S3-compatible storage adapter")
extends naturally to backup tooling — using a generic S3-compatible sync tool keeps the backup
procedure itself vendor-neutral, consistent with 001's own `StoragePort` abstraction design intent.
If RustFS were later replaced with a different S3-compatible backend, the same backup procedure
continues to work unchanged.

**Alternatives considered**:
- *RustFS-native backup/replication feature (if any)*: rejected — would reintroduce a
  RustFS-specific dependency into operational tooling, contradicting the S3-compatible-by-contract
  principle applied one layer up (to operations, not just application code).

## Decision 3: Security scanning tools — GitHub-native/Action-marketplace tools, no paid SaaS

**Decision**: Dependency scanning via `pip-audit` (Python) and `npm audit` (Node, already available
via the existing `npm install` step) in a new `security-scan.yml` workflow; secret scanning via a
gitleaks-class GitHub Action; container scanning via a Trivy-class GitHub Action against built
images before publish.

**Rationale**: SECURITY.md explicitly requires all three (dependency, secret, container scanning) as
Supply chain controls. GitHub Actions marketplace tools require no additional paid service, no new
account/credential setup beyond what CI already has, and integrate directly with the existing
`.github/workflows/` structure — consistent with Constitution XV's low-friction self-hosting bias
applied to the project's own release engineering.

**Alternatives considered**:
- *A commercial SaaS scanning platform (e.g., Snyk)*: rejected — introduces a paid dependency and
  external account requirement for a project whose own deployment story is explicitly
  self-hosting/low-friction; GitHub-native tools satisfy SECURITY.md's requirement without it.

## Decision 4: Release trigger — git tag push, not a manual GitHub Release button click alone

**Decision**: `release.yml` triggers on push of a tag matching `v*.*.*` (SemVer), building and
publishing images automatically; a GitHub Release entry is created as an output of this automated
process, not the triggering action itself.

**Rationale**: Matches DEPLOYMENT.md's already-documented "tagged commit on main -> production" Git
mapping exactly — tagging IS the release action per existing architecture docs, so the workflow
trigger should be the tag push itself, keeping the release process fully reproducible from git
history alone (no separate manual UI step required to initiate a build).

**Alternatives considered**:
- *Manual `workflow_dispatch` only*: rejected — would decouple "a version was tagged" from "a
  release was built," creating a window where a tag exists without a corresponding published image,
  contradicting SC-003's traceability requirement.

## Decision 5: Waiver mechanism — a checked-in waiver file, not an ad-hoc workflow re-run override

**Decision**: A security-scan finding waiver (FR-013) is recorded as an entry in a checked-in
`security-waivers.yml` file (finding ID, reason, approver, expiry date) that the scanning workflow
reads and respects — not a manual "skip this check" button in the CI UI.

**Rationale**: FR-013 requires the waiver be "explicit, documented... never a silent bypass." A
checked-in file is itself an auditable, version-controlled record (Constitution XII) reviewable in
the same PR process as any other change, whereas an ad-hoc CI re-run override leaves no durable
trace of who approved skipping a specific finding or why.

**Alternatives considered**:
- *Re-running the workflow with a bypass input flag, no persisted record*: rejected — satisfies
  "not a hard block forever" but fails "never a silent bypass," since nothing durable records the
  decision.

## Decision 6: No new application dependency

**Decision**: This feature adds no new Python/Node runtime dependency to `apps/api`/`apps/web` —
all new tooling (`pg_dump`, sync tool, scanners) runs at the infrastructure/CI layer, not imported
into application code.

**Rationale**: Consistent with this session's "no new dependency unless genuinely justified"
discipline, and directly supported by this feature's own Constitution Check (no domain module
touched) — there is no application code path that would import any of this feature's tooling.

**Alternatives considered**: None seriously — this is infrastructure work by definition; the
question of adding an application dependency does not arise.
