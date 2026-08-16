# Feature Specification: Hardening, Backup & Release

**Feature Branch**: `022-hardening-backup-release`

**Created**: 2026-08-14

**Status**: Draft

**Input**: User description: "Prepare Agenith for production self-hosting with backup/restore,
security hardening and repeatable versioned releases. Sources: PRD §25 (Deployment — self-hosted via
Docker Compose, separate configuration for development/staging/homologation/production; production
goal: clone/release package + environment configuration + one Compose command, no source-code edits
required), §27 (Security baseline — password hashing, short-lived sessions, CSRF, rate limiting,
encrypted provider secrets, server-side tenant authorization, signed/expiring object URLs, immutable
audit records, secure headers/CORS, dependency and secret scanning in CI), docs/architecture/
DEPLOYMENT.md (authoritative — environment strategy, suggested Git-to-environment mapping
[feature/* -> dev, develop -> staging, release/* -> homologation, tagged commit on main ->
production], Compose file layout already established [docker-compose.yml + compose.{dev,staging,homolog,
prod}.yml], Production goals: no source bind mounts, image tags not mutable source state, migration
job/step, HTTPS at reverse proxy, health checks, restart policies, backup/restore runbook, minimum
host ports exposed), docs/architecture/SECURITY.md (authoritative — Threat boundaries, Required
controls per domain [Identity/Authorization/Secrets/AI/Storage/Web-API], Supply chain: lock
dependencies, dependency scanning, secret scanning, container scanning before production releases).
Dependencies (per specs/FEATURE-DEPENDENCIES.yaml, authoritative over the backlog brief's broader
list): 001-foundation-monorepo-infra (implemented), 008-files-storage (design-prepared, provisional),
017-notification-center-email (design-prepared this session, provisional),
021-observability-profile (design-prepared this session, provisional). In scope: PostgreSQL
backup/restore procedure, RustFS/object backup strategy, Redis recovery expectations documented,
production Compose hardening, secrets and TLS deployment guidance, dependency/container security
scanning, database migration release procedure, versioned Docker image/tag strategy, release
checklist and rollback plan. Out of scope: managed cloud service, Kubernetes requirement,
zero-downtime multi-region platform. Human decisions (Clarifications): SemVer git tags for image
versioning (tagged commit on main -> production, per DEPLOYMENT.md's already-documented Git
mapping); GitHub Container Registry (ghcr.io) as the image publishing destination."

## Clarifications

### Session 2026-08-14

- Q: What should Agenith use to version and tag production container images? → A: SemVer git tags
  (vMAJOR.MINOR.PATCH on `main`), matching DEPLOYMENT.md's already-documented "tagged commit on
  main -> production" Git mapping.
- Q: Where should versioned production Docker images be published? → A: GitHub Container Registry
  (ghcr.io) — integrates directly with GitHub Actions (no extra credential setup), matches
  ADR-0011's GPLv3 public-distribution intent, common default for self-hosted OSS.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Operator installs Agenith on a clean server without editing source (Priority: P1)

An operator provisions a fresh server, clones the release package (or pulls versioned images),
supplies environment configuration (secrets, hostnames), and runs one Compose command to bring up a
fully functional production instance — with zero source-code edits.

**Why this priority**: This is the feature's — and PRD §25's — defining acceptance baseline
("Production goal: clone/release package + environment configuration + one Compose command; no
source-code edits required," backlog acceptance baseline "A clean server can install without code
edits"). Every other capability in this feature exists to make this one scenario safe and real.

**Independent Test**: Provision a clean test VM/container host; follow only the published
installation documentation (no source edits); confirm the full stack reaches healthy state and is
reachable over HTTPS.

**Acceptance Scenarios**:

1. **Given** a clean server with only Docker/Compose installed, **When** an operator clones the
   release package (or references a specific versioned release) and supplies required environment
   variables (secrets, hostnames, TLS configuration), **Then** running the documented Compose
   command brings up postgres/redis/rustfs/api/worker/web at healthy state with zero source-code
   modification.
2. **Given** the production Compose configuration, **When** inspected, **Then** it contains no
   source bind mounts (DEPLOYMENT.md Production goals) — the running containers execute only
   versioned, built images.
3. **Given** a first-time production startup, **When** the API container starts, **Then** pending
   database migrations are applied via a dedicated migration job/step before the API begins serving
   traffic — not as an implicit side effect of API startup racing other replicas (DEPLOYMENT.md
   Production goals).
4. **Given** the production stack is running, **When** accessed externally, **Then** it is reachable
   only over HTTPS via a reverse proxy, with a minimum necessary set of host ports exposed
   (DEPLOYMENT.md Production goals).

---

### User Story 2 - Operator backs up and restores all durable state (Priority: P1)

An operator follows a documented, tested procedure to back up PostgreSQL, RustFS object data, and
understands Redis's recovery posture — and can restore from that backup to recover from data loss.

**Why this priority**: Equal priority to Story 1 — a production system without a proven restore
path is not actually production-ready regardless of how cleanly it installs (backlog acceptance
baseline "Backup restore is tested/documented").

**Independent Test**: Take a backup of a running instance with representative data across
Organizations/Projects/Ideas/Tasks/files; simulate data loss (fresh environment); restore from the
backup; confirm the restored instance matches the original's state.

**Acceptance Scenarios**:

1. **Given** a running production instance, **When** the documented PostgreSQL backup procedure is
   executed, **Then** it produces a backup artifact sufficient to fully restore the database's state
   (all tenancy, RBAC, Ideas, Tasks, approvals, notifications, and audit data — every table any
   prepared feature 003-021 introduces).
2. **Given** a PostgreSQL backup artifact, **When** the documented restore procedure is executed
   against a fresh PostgreSQL instance, **Then** the resulting database is behaviorally identical to
   the source at backup time (User Story 2 Independent Test).
3. **Given** a running production instance with objects stored via 008's `StoragePort`/RustFS
   adapter, **When** the documented RustFS/object backup procedure is executed, **Then** it produces
   a backup sufficient to restore all stored objects (attachments, avatars, brainstorm images,
   documents, agent/run artifacts per PRD §20's object type list).
4. **Given** Redis's role as a non-authoritative, ephemeral-concerns store (Constitution: "Redis is
   not a source of truth"), **When** Redis data is lost, **Then** the documented recovery
   expectation is that no durable application data is lost — Redis is expected to be rebuildable
   from PostgreSQL/application state, not separately backed up as a source of truth (backlog: "Redis
   recovery expectations documented").
5. **Given** a full backup/restore drill (PostgreSQL + RustFS), **When** completed, **Then** the
   restored instance's data is verified against the source instance via a documented verification
   step, not merely assumed correct because the restore command exited successfully.

---

### User Story 3 - Release engineer ships a versioned, security-scanned release (Priority: P1)

A release engineer tags a release, triggers a build that produces versioned container images
(SemVer-tagged, published to ghcr.io per Clarifications), passing dependency/secret/container
security scans, and follows a release checklist before promoting to production — with a documented
rollback path if the release needs to be reverted.

**Why this priority**: Equal priority to Stories 1-2 — this is what makes Story 1's "versioned
artifacts rather than unpinned main" (backlog acceptance baseline) actually true on an ongoing
basis, not just at the moment this feature ships.

**Independent Test**: Tag a test release; confirm CI produces SemVer-tagged images published to
ghcr.io, confirm dependency/secret/container scans run and block on a known-critical finding,
confirm the release checklist and rollback procedure are followable end-to-end.

**Acceptance Scenarios**:

1. **Given** a commit on `main` is tagged `vMAJOR.MINOR.PATCH` (Clarifications), **When** the release
   pipeline runs, **Then** it builds and publishes `api`/`worker`/`web` container images to ghcr.io
   tagged with that exact version (Clarifications, backlog acceptance baseline "Production uses
   versioned artifacts rather than unpinned main").
2. **Given** a release build, **When** dependency scanning, secret scanning, and container scanning
   (SECURITY.md Supply chain) run, **Then** a known-critical finding in any of the three blocks the
   release from being marked ready for production promotion (backlog acceptance baseline "Security/
   release checklist blocks known critical gaps").
3. **Given** a release candidate has passed all scans, **When** a release engineer follows the
   release checklist, **Then** every checklist item (migration dry-run, backup taken immediately
   before promotion, health checks post-deploy, rollback plan confirmed available) is explicitly
   addressed before promotion to production.
4. **Given** a production release is found to have a critical issue after promotion, **When** the
   documented rollback procedure is followed, **Then** the previous known-good versioned image can
   be redeployed without requiring a new build, and any migration applied by the bad release has a
   documented reversal path or explicit accepted-irreversibility note.

---

### Edge Cases

- What happens when a database migration in a release is irreversible (e.g., a destructive column
  drop) and the release needs to be rolled back? The release checklist (User Story 3 scenario 3)
  MUST require every migration to be classified as reversible or irreversible before release, and an
  irreversible migration MUST require an explicit backup-immediately-before-promotion step (User
  Story 3 scenario 3) as its rollback substitute, since the code can roll back but the schema/data
  change cannot always be undone in place.
- What happens when a backup is taken while writes are actively occurring (no maintenance window)?
  The documented PostgreSQL backup procedure MUST produce a consistent point-in-time snapshot (not a
  torn/inconsistent one) even under concurrent writes — this is a property of the chosen backup
  method (e.g., a transactionally consistent dump), not an operational timing requirement placed on
  the operator.
- What happens when a security scan (dependency/secret/container) produces a finding that is a false
  positive or an accepted risk? The release checklist MUST support an explicit, documented
  override/waiver path for a specific finding (with a recorded reason) — a scan blocking release
  forever on an unfixable/accepted finding would make the pipeline unusable, but the override MUST be
  explicit and recorded, never silent.
- What happens to in-flight requests during a production deployment (image update)? This feature
  does not require zero-downtime deployment (explicit non-goal: "Zero-downtime multi-region
  platform") — a brief service interruption during redeploy is acceptable, but health checks
  (DEPLOYMENT.md Production goals, already-required) MUST ensure traffic is not routed to a
  not-yet-ready container after redeploy.
- What happens when RustFS backup and PostgreSQL backup are taken at slightly different times (not
  perfectly atomic across both stores)? The documented backup procedure MUST note this as a known
  consistency boundary and recommend a backup ordering (e.g., pause writes briefly, or accept
  eventual-consistency risk for object references created in the gap) rather than silently assuming
  perfect cross-store atomicity that Compose-based self-hosting cannot practically guarantee.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST be installable on a clean server using only Docker/Compose and
  documented environment configuration, with zero source-code edits required (User Story 1 scenario
  1, PRD §25's Production goal).
- **FR-002**: The production Compose configuration MUST NOT use source bind mounts — running
  containers MUST execute only versioned, built images (User Story 1 scenario 2, DEPLOYMENT.md).
- **FR-003**: Database migrations MUST be applied via a dedicated migration job/step that completes
  before the API begins serving production traffic (User Story 1 scenario 3, DEPLOYMENT.md).
- **FR-004**: The production deployment MUST be reachable only over HTTPS via a reverse proxy, with a
  documented minimum set of exposed host ports (User Story 1 scenario 4, DEPLOYMENT.md).
- **FR-005**: The system MUST provide a documented, tested PostgreSQL backup procedure producing a
  transactionally consistent artifact sufficient to fully restore database state, covering every
  table introduced by features 003-021 (User Story 2 scenario 1, Edge Cases — consistent snapshot
  under concurrent writes).
- **FR-006**: The system MUST provide a documented, tested PostgreSQL restore procedure, verified to
  produce a behaviorally identical database to the backup source (User Story 2 scenario 2).
- **FR-007**: The system MUST provide a documented RustFS/object backup and restore strategy covering
  every object type PRD §20 lists (attachments, avatars, brainstorm images, documents, agent/run
  artifacts) (User Story 2 scenario 3).
- **FR-008**: The system MUST document Redis's recovery posture as non-authoritative and rebuildable
  from PostgreSQL/application state — Redis is explicitly NOT backed up as a source of truth (User
  Story 2 scenario 4, Constitution "Redis is not a source of truth").
- **FR-009**: A full backup/restore drill MUST include a documented verification step confirming
  restored data matches the source, not merely that the restore command exited successfully (User
  Story 2 scenario 5). "Matches" is defined concretely as: per-table row counts are equal between
  source and restored database, AND a representative spot-check of specific entities (at minimum:
  one Organization, one Project, one Idea, one Task, one uploaded file) is byte/field-identical
  between source and restored copies (CHK001) — a row-count-only comparison alone is insufficient.
- **FR-009a**: A backup or restore procedure that fails partway through (e.g., interrupted, disk
  full) MUST NOT leave an artifact indistinguishable from a valid, complete backup — the procedure
  MUST either produce a complete artifact or clearly fail with no artifact usable as a restore
  source (CHK002).
- **FR-010**: The backup procedure MUST document the consistency boundary between PostgreSQL and
  RustFS backups when they are not taken atomically together, with a recommended mitigation (Edge
  Cases).
- **FR-011**: Production container images (`api`, `worker`, `web`) MUST be versioned using SemVer
  git tags on `main` and published to GitHub Container Registry (ghcr.io) (Clarifications, User
  Story 3 scenario 1, backlog acceptance baseline).
- **FR-012**: The release pipeline MUST run dependency scanning, secret scanning, and container
  scanning on every release build, and a known-critical finding in any of the three MUST block the
  release from being marked ready for production promotion (User Story 3 scenario 2, SECURITY.md
  Supply chain).
- **FR-013**: A security scan finding MUST support an explicit, documented override/waiver with a
  recorded reason — never a silent bypass (Edge Cases). A waiver MUST carry an optional expiry date;
  a waiver with no expiry MUST be flagged for periodic re-review (at minimum, listed in the release
  checklist as an item to reconsider) rather than being permitted to silently persist unreviewed
  indefinitely (CHK003).
- **FR-013a**: "Known-critical finding" (FR-012) MUST be evaluated using each scanning tool's own
  native severity taxonomy applied consistently — a dependency-scan Critical-severity CVE, a
  secret-scan detection of an actual credential pattern (secret scanners do not have graded
  severity; any true-positive detection is treated as critical), and a container-scan
  Critical-severity CVE all independently trigger the block; the three scan types are not required
  to share a single unified severity scale, only to each apply their own tool's Critical-equivalent
  threshold (CHK004).
- **FR-014**: The system MUST provide a release checklist covering, at minimum: migration
  reversibility classification, a backup taken immediately before promotion, post-deploy health
  verification, and rollback-plan confirmation — every item explicitly addressed before production
  promotion (User Story 3 scenario 3, Edge Cases — irreversible migration handling).
- **FR-015**: The system MUST provide a documented rollback procedure allowing redeployment of the
  previous known-good versioned image without a new build, and MUST require every migration to carry
  a documented reversal path or an explicit accepted-irreversibility note (User Story 3 scenario 4,
  Edge Cases). The reversibility classification MUST be recorded and checked as part of the release
  checklist (FR-014) BEFORE that release is promoted to production — an irreversible migration MUST
  NOT reach production without its required backup-immediately-before-promotion step having already
  been enforced by the checklist gate, not merely documented after the fact (CHK005).
- **FR-015a**: The rollback procedure MUST explicitly address the case where new data has already
  been written under the rolled-back release's schema/behavior before rollback is initiated — this
  MUST be documented as an acknowledged data-loss/data-incompatibility risk requiring case-by-case
  operator judgment (e.g., restoring from the pre-promotion backup, accepting loss of
  post-promotion writes), not silently assumed away as if rollback always occurs before any new
  data exists (CHK006).
- **FR-016**: Production deployment MUST use health checks to ensure traffic is not routed to a
  not-yet-ready container after a redeploy — zero-downtime deployment itself is explicitly out of
  scope (Edge Cases, non-goals).

### Key Entities

- **ReleaseArtifact**: Not a persisted database entity — a conceptual/documentation construct
  representing a SemVer-tagged set of `api`/`worker`/`web` images published to ghcr.io, associated
  with the git tag that produced it, the scan results that passed, and the checklist completion
  record (FR-011, FR-012, FR-014).
- **BackupArtifact**: Not a persisted database entity — the PostgreSQL dump/snapshot and RustFS
  object backup produced by the documented procedures (FR-005, FR-007), stored outside the
  application's own database (operator-managed storage, out of this feature's scope to prescribe a
  specific destination beyond documenting the requirement).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A clean-server installation completes successfully with zero source-code edits,
  verified by following only the published documentation on a fresh test host (FR-001, backlog
  acceptance baseline).
- **SC-002**: 100% of a full backup/restore drill (PostgreSQL + RustFS) results in a restored
  instance whose data verifiably matches the source instance, verified by a documented comparison
  step (FR-006, FR-007, FR-009, backlog acceptance baseline "Backup restore is tested/documented").
- **SC-003**: 100% of production releases are traceable to a specific SemVer-tagged, ghcr.io-
  published image — zero production deployments reference an unpinned/mutable `main` build (FR-011,
  backlog acceptance baseline "Production uses versioned artifacts rather than unpinned main").
- **SC-004**: 100% of release builds with a known-critical dependency/secret/container-scan finding
  (and no recorded waiver) are blocked from production promotion, verified by a representative test
  release containing a deliberately introduced known-critical finding (FR-012, backlog acceptance
  baseline "Security/release checklist blocks known critical gaps").
- **SC-005**: 100% of release checklist items are explicitly addressed (checked or waived-with-
  reason) before a representative test release is promoted — zero silent skips (FR-013, FR-014).

## Assumptions

- Per `specs/FEATURE-DEPENDENCIES.yaml` (authoritative), this feature's design dependencies are
  001, 008, 017, 021 — not the broader list in the backlog brief (which also names 002). 002 is
  implemented (pre-session), so its absence from the dependency map does not create a gap; it is
  simply not a blocking design dependency for this feature's own scope (identity/auth hardening is
  already covered by SECURITY.md's Identity section, not something this feature re-specifies).
- 008 (files-storage), 017 (notification-center-email), and 021 (observability-profile) are all
  `PROVISIONAL_DESIGN_DEPENDENCY` — none has completed final human review. This feature's backup
  scope (FR-007) references 008's object types and PRD §20's list directly (stable, already
  documented), so proceeding is safe; if 008's final review changes the object-type list or storage
  contract materially, FR-007 requires revalidation.
- The specific backup tooling (e.g., `pg_dump` vs. continuous WAL archiving, a specific RustFS/S3
  sync tool) is an implementation-time choice for `/speckit-plan`'s research.md, not a spec-level
  decision — this spec requires the properties (consistent, restorable, verified) not a named tool.
- CI security scanning (FR-012) extends the existing `.github/workflows/ci.yml` rather than
  replacing it — the existing lint/typecheck/test jobs are unaffected; scanning and release jobs are
  additive.
- "Known-critical" (FR-012, SC-004) means a finding classified as Critical severity by the scanning
  tool's own standard severity taxonomy (e.g., a CVSS-critical CVE) — this feature does not invent a
  custom severity taxonomy.
