# Tasks: Hardening, Backup & Release

**Input**: Design documents from `/specs/022-hardening-backup-release/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/operations-contracts.md](contracts/operations-contracts.md)

**Tests**: Included — plan.md's Testing Strategy requires 9 scenarios (backup/restore round-trip
correctness x2, concurrent-write consistency, migration-job-before-traffic, no-source-bind-mounts,
scan-blocks-on-critical, waiver-path-works, release-produces-tagged-image, rollback-works). Not
optional.

**Organization**: Tasks grouped by user story (US1–US3, per spec.md priorities, all P1).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3, or blank for Setup/Foundational/Polish

## Path Conventions

New `scripts/backup/`, `scripts/restore/`, `.github/workflows/{security-scan,release}.yml`,
`docs/operations/`. Extends `docker-compose.prod.yml`, `docs/architecture/{DEPLOYMENT,SECURITY}.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New directories and file scaffolding.

- [x] T001 [P] Create `scripts/{backup,restore}/` directory scaffolds.
- [x] T002 [P] Create `docs/operations/` directory scaffold.
- [x] T003 [P] Create `.github/workflows/{security-scan.yml,release.yml}` empty scaffolds.
- [x] T004 [P] Create `security-waivers.yml` scaffold (empty list) at repository root (data-model.md).

**Checkpoint**: Directory structure exists.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Backup/restore scripts and scan tooling every user story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–5.

- [x] T005 [P] Implement `scripts/backup/backup_postgres.sh` — `pg_dump -Fc`, fails clean on interruption, no partial artifact left (FR-005, FR-009a, research.md Decision 1, depends on T001).
- [x] T006 [P] Implement `scripts/restore/restore_postgres.sh` — `pg_restore`, refuses non-empty target without `--force` (FR-006, depends on T001).
- [x] T007 [P] Implement `scripts/restore/verify_restore.sh` — row-count + representative entity spot-check comparison (FR-009, depends on T001).
- [x] T008 [P] Implement `scripts/backup/backup_rustfs.sh` — S3-compatible sync (FR-007, research.md Decision 2, depends on T001).
- [x] T009 [P] Implement `scripts/restore/restore_rustfs.sh` (FR-007, depends on T001).
- [x] T010 Author `.github/workflows/security-scan.yml` — dependency (`pip-audit`, `npm audit`), secret, container scan jobs, reads `security-waivers.yml` (FR-012, FR-013, research.md Decision 3/5, depends on T003, T004).

### Foundational tests

- [x] T011 [P] Test: `backup_postgres.sh` + `restore_postgres.sh` + `verify_restore.sh` round-trip against a seeded test database passes (FR-006, FR-009, SC-002) — CI job in `security-scan.yml` or a dedicated `backup-drill.yml`.
- [x] T012 [P] Test: `backup_postgres.sh` run against a database under simulated concurrent write load produces a consistent snapshot (FR-005, research.md Decision 1).
      — 2026-08-16 disposable drill: 5,000-row seed plus concurrent inserts; final source had
      6,600 rows and the restored transactionally consistent snapshot had 6,212 rows. The drill
      also found and fixed restoration output leaking the credential-bearing target URL.
- [x] T013 [P] Test: an interrupted backup run leaves no artifact usable as a valid restore source (FR-009a).

**Checkpoint**: Foundation ready — backup/restore round-trip and scanning tooling testable in
isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Operator installs Agenith on a clean server without editing source (Priority: P1) 🎯 MVP

**Goal**: Production Compose hardening (FR-001–FR-004).

**Independent Test**: Provision a clean host; follow only published docs; confirm healthy stack
reachable over HTTPS.

### Tests for User Story 1 ⚠️

- [x] T014 [P] [US1] Test: structural lint over `docker-compose.prod.yml` confirming zero source bind mounts (FR-002) — CI job.
- [x] T015 [P] [US1] Test: migration job/step completes before `api` healthcheck can pass (FR-003) — a Compose-based integration test.
      — 2026-08-16 live Compose evidence: `migrate` exited 0 at 05:00:24.196Z, before API start at
      05:00:24.695Z; rendered production config requires `service_completed_successfully`.
- [X] T016 [P] [US1] Test: clean-server install completes with zero source edits, following only published documentation (FR-001, SC-001) — manual/documented drill, scripted where feasible.
      — PASS 2026-08-20: ver drill-evidence-2026-08-20.md (checkout limpo, migrate-antes-do-api comprovado, sem mounts de fonte, health 200; achado: doc deve parear DATABASE_URL↔POSTGRES_PASSWORD).

### Implementation for User Story 1

- [x] T017 [US1] Extend `docker-compose.prod.yml` with a dedicated migration job/step (`alembic upgrade head`) gating `api` startup (FR-003, depends on T001).
- [x] T018 [US1] Confirm/tighten `docker-compose.prod.yml` restart policies and healthcheck coverage across all services (FR-004, depends on T017).
- [x] T019 [US1] Document reverse-proxy/HTTPS and minimum-exposed-ports guidance in `docs/architecture/DEPLOYMENT.md` (FR-004, depends on T018).
- [x] T020 [US1] Document the clean-install procedure (clone/pull versioned images, environment configuration, one Compose command) in `docs/architecture/DEPLOYMENT.md` (FR-001).

**Checkpoint**: Clean-server install hardening independently functional and testable.

---

## Phase 4: User Story 2 - Operator backs up and restores all durable state (Priority: P1)

**Goal**: Documented, verified backup/restore procedures (FR-005–FR-010, FR-009a).

**Independent Test**: Full backup/restore drill across Postgres + RustFS with verification.

### Tests for User Story 2 ⚠️

- [x] T021 [P] [US2] Test: full backup/restore drill (Postgres + RustFS) against representative seeded data passes `verify_restore.sh`'s row-count + spot-check comparison (FR-006, FR-007, FR-009, SC-002) — extends T011.
- [x] T022 [P] [US2] Test: RustFS backup/restore round-trip byte-for-byte equivalence across all PRD §20 object types (FR-007).

### Implementation for User Story 2

- [x] T023 [US2] Author `docs/operations/BACKUP-RESTORE-RUNBOOK.md` — full documented procedure covering Postgres (FR-005, FR-006), RustFS (FR-007), Redis recovery posture (FR-008), cross-store consistency boundary (FR-010) (depends on T005-T009).
- [x] T024 [US2] Add Redis-non-authoritative recovery note to `docs/architecture/DEPLOYMENT.md`/`SECURITY.md` cross-reference (FR-008, depends on T023).

**Checkpoint**: Backup/restore procedures independently functional, tested, and documented.

---

## Phase 5: User Story 3 - Release engineer ships a versioned, security-scanned release (Priority: P1)

**Goal**: Release pipeline, checklist, rollback (FR-011–FR-016, FR-013a, FR-015a).

**Independent Test**: Tag a release; confirm scanning, gating, publishing, checklist, and rollback
all function end-to-end.

### Tests for User Story 3 ⚠️

- [x] T025 [P] [US3] Test: release build with a deliberately introduced known-critical fixture finding is blocked from promotion (FR-012, FR-013a, SC-004) — CI job against a fixture branch.
      — scan-checker fixtures cover pip/npm/secret/container critical thresholds and all block.
- [x] T026 [P] [US3] Test: applying a `security-waivers.yml` entry for the fixture finding unblocks promotion, with the waiver recorded/visible in workflow output (FR-013, SC-005).
      — active, expired and mismatched waiver fixtures pass; checker emits auditable WAIVED output.
- [x] T027 [P] [US3] Test: a waiver with no expiry is flagged in the release checklist for periodic re-review (FR-013).
      — indefinite waiver fixture is returned for RE-REVIEW NEEDED output; checklist requires review.
- [ ] T028 [P] [US3] Test: tagging `vX.Y.Z` produces images tagged identically, published to ghcr.io (FR-011, SC-003).
      — PARCIAL 2026-08-20: propagação de tag validada localmente (drill-evidence); push real ao ghcr.io permanece decisão humana (empurrar tag dispara release.yml).
- [x] T029 [P] [US3] Test: release checklist gate blocks promotion when an irreversible migration's backup-immediately-before-promotion step has not been enforced (FR-014, FR-015, CHK005).
      — structural regression proves publish depends on scan plus the protected human environment,
      while the checklist explicitly requires the immediate backup for irreversible migrations.
- [X] T030 [P] [US3] Test: rollback procedure redeploys the previous versioned image without a new build (FR-015).
      — PASS 2026-08-20: v0.0.1→v0.0.0 sem rebuild (contagem de imagens inalterada; build: null estrutural), health 200 pós-rollback (drill-evidence).

### Implementation for User Story 3

- [x] T031 [US3] Complete `.github/workflows/release.yml` — tag-triggered build, invoke `security-scan.yml`, publish to ghcr.io on pass (FR-011, FR-012, research.md Decision 4, depends on T010).
- [x] T032 [US3] Implement release-checklist gate as a required manual-approval workflow step (FR-014, depends on T031).
- [x] T033 [US3] Author `docs/operations/RELEASE-CHECKLIST.md` — migration reversibility classification, pre-promotion backup, post-deploy health verification, rollback-plan confirmation, waiver-expiry review item (FR-014, FR-015, CHK005, depends on T032).
- [x] T034 [US3] Author `docs/operations/ROLLBACK-PROCEDURE.md` — redeploy previous image, migration reversal/accepted-irreversibility handling, post-promotion-writes data-loss-risk acknowledgment (FR-015, FR-015a, depends on T033).
- [x] T035 [US3] Extend `docs/architecture/SECURITY.md` with the waiver procedure reference (FR-013, depends on T010).

**Checkpoint**: Release pipeline, checklist, and rollback independently functional and testable.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [x] T036 [P] Cross-link `DEPLOYMENT.md`/`SECURITY.md`/`docs/operations/*` for discoverability (FR-012's documentation completeness).
- [x] T037 [P] Confirm existing `.github/workflows/ci.yml` (lint/typecheck/test) is unaffected by new workflows (plan.md Assumptions — additive, not replacing).
- [ ] T038 Full quickstart.md validation run (all 3 scenarios) against a disposable test environment.
      — 2026-08-20: cenário 1 (clean install) executado, ver `drill-evidence-2026-08-20.md`.
      — 2026-08-23: cenário 2 (backup/restore) executado ponta a ponta contra alvo descartável,
      12 checks incluindo controles negativos (`scripts/validate/drill_022_backup_restore.sh`).
      Achou quatro defeitos, todos corrigidos — ver `drill-evidence-2026-08-23.md`.
      — Cenário 3 continua bloqueado: exige empurrar uma tag e publicar no ghcr.io.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, independent of US1's specific
  Compose changes but shares Phase 2's backup scripts) → Phase 5 (US3, depends on Phase 2's scanning
  tooling and benefits from Phase 3's hardened `docker-compose.prod.yml` being in place for realistic
  rollback testing) → Phase 6 (Polish).
- US1, US2 may proceed largely in parallel once Phase 2 is complete; US3 benefits from both being
  done first (a realistic release/rollback drill needs a hardened Compose config and working backup
  scripts) but is not strictly blocked by them.

## Parallel Execution Examples

- Within Phase 2: T005-T009 (all different script files) in parallel; T011-T013 (tests) in
  parallel.
- Within Phase 3: T014-T016 (tests) in parallel.
- Within Phase 5: T025-T030 (all test files/jobs) in parallel.

## Suggested MVP Scope

User Story 1 (Phase 3) alone satisfies the backlog's most foundational acceptance baseline ("A
clean server can install without code edits") and is independently valuable. User Story 1 + User
Story 2 (Phases 3-4) together deliver a genuinely production-safe baseline (installable AND
recoverable) before the release-engineering automation (User Story 3, Phase 5) is added — though
Story 3 should not be deferred long given SC-003's "no unpinned main in production" requirement is
otherwise unenforceable.
