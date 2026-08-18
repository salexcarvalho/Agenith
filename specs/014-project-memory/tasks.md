# Tasks: Project Memory

**Input**: Design documents from `/specs/014-project-memory/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/project-memory-api.md](contracts/project-memory-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 10 scenarios (default isolation,
structural cross-project denial, grant creates logged access, immediate grant revocation, dual-scope
grant authority, cross-project write rejection, retention expiry enforcement, explicit deletion
enforcement, provenance completeness, tenant isolation). Not optional.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P1/P2/P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

Extends the existing `apps/api/src/agenith/agents/{api,application,domain,infrastructure}/` module
(012). Tests in `apps/api/tests/agents/`. Extends `apps/web/src/features/agents/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Extend existing module with new subdirectory awareness (no new directories needed —
same module).

- [X] T001 [P] Create `apps/api/tests/agents/test_memory.py`, `test_memory_isolation.py`, `test_grants.py`, `test_retention.py` scaffolds (empty test files, imports only).

**Checkpoint**: Test scaffolds exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables and the two-method structural isolation repository layer every user story
depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [X] T002 Extend SQLAlchemy ORM models in `apps/api/src/agenith/agents/infrastructure/models.py` — add `MemoryRecord`, `MemoryAccessGrant` (partial unique index on `(source_project_id, target_project_id) WHERE revoked_at IS NULL`), `MemoryAccessLog`, `MemoryRetentionPolicy` per data-model.md.
- [X] T003 Generate the Alembic migration `apps/api/migrations/versions/<rev>_agents_memory_tables.py` creating all 4 tables from T002 (depends on T002).
- [X] T004 [P] Implement `apps/api/src/agenith/agents/domain/entities.py` additions (MemoryRecord, MemoryAccessGrant, MemoryRetentionPolicy dataclasses) and `errors.py` additions (`NoActiveGrant`, `CrossProjectWriteRejected`), framework-free (Constitution VII).
- [X] T005 Implement `apps/api/src/agenith/agents/infrastructure/repository.py` additions — `get_project_memory(project_id)` (same-Project only, no other-project parameter, FR-004/FR-005) and `get_granted_cross_project_memory(target_project_id, source_project_id)` (internally requires an active `MemoryAccessGrant`, research.md Decision 1) as the ONLY two read methods (depends on T002).
- [X] T006 [P] Implement `apps/api/src/agenith/agents/infrastructure/repository.py` additions — grant CRUD, retention policy CRUD, `write_memory_record(project_id, ...)` (no cross-project write parameter exists, FR-013) (depends on T002).

### Foundational tests

- [X] T007 [P] Code-structure test in `apps/api/tests/agents/test_memory_isolation.py` — reflects over `repository.py` and asserts exactly two memory-read methods exist, confirming no unchecked cross-project read path (FR-005, CHK001).
- [X] T008 Migration test in `apps/api/tests/test_migrations.py` (extends 002-013's pattern) asserting all 4 tables exist with correct constraints (including the partial unique index), downgrade cleanly reverses (depends on T003).

**Checkpoint**: Foundation ready — structural isolation repository layer testable in isolation,
user story implementation can begin.

---

## Phase 3: User Story 1 - System records project memory with provenance (Priority: P1) 🎯 MVP

**Goal**: Memory record creation with provenance, audit-linked read/write events (FR-001–FR-003).

**Independent Test**: An agent run produces a memory item, confirm stored with correct provenance
and retrievable within its own Project.

### Tests for User Story 1 ⚠️

- [X] T009 [P] [US1] Integration test: run produces memory → `MemoryRecord` with `source_run_id`/`source_agent_id`/`created_at` populated (FR-001) — `apps/api/tests/agents/test_memory.py`.
- [X] T010 [P] [US1] Integration test: retrieval includes full provenance, never omitted (FR-002, SC-002) — `apps/api/tests/agents/test_memory.py`.
- [X] T011 [P] [US1] Integration test: memory read/write during a run appears in that run's `Step` history (FR-003) — `apps/api/tests/agents/test_memory.py`.
- [X] T011a [P] [US1] Code-structure/integration test confirming `write_memory_record` has no parameter accepting a Project other than the run's own executing Project — a run cannot write cross-project memory (FR-013, Edge Cases) — `apps/api/tests/agents/test_memory_isolation.py`.
- [X] T012 [P] [US1] Integration test (negative path — tenant isolation): non-member memory GET → 404 (FR-014) — `apps/api/tests/agents/test_tenant_isolation.py`.

### Implementation for User Story 1

- [X] T013 [US1] Implement `apps/api/src/agenith/agents/application/record_memory.py` — writes via T006's `write_memory_record`, links to the calling `Step` (FR-003) (depends on T006).
- [X] T014 [US1] Implement `apps/api/src/agenith/agents/application/retrieve_memory.py` — wraps T005's `get_project_memory`, filters expired/deleted (depends on T005).
- [X] T015 [US1] Implement API route (GET same-Project memory) in `apps/api/src/agenith/agents/api/routes.py` (depends on T014).
- [X] T016 [US1] Extend 012's `build_project_context.py` to call `retrieve_memory.py` instead of its own minimal inline read (depends on T014).

**Checkpoint**: Memory recording and retrieval independently functional and testable.

---

## Phase 4: User Story 2 - Retrieval and isolation hold by default (Priority: P1)

**Goal**: Structural cross-project denial without a grant (FR-004–FR-005).

**Independent Test**: Create memory in two Projects, confirm Project A retrieval never includes
Project B without a grant.

### Tests for User Story 2 ⚠️

- [X] T017 [P] [US2] Integration test: multi-Project fixture, no grant → Project B retrieval of Project A's memory returns `[]`, not an error (FR-005, SC-001) — `apps/api/tests/agents/test_memory_isolation.py`.
- [X] T018 [P] [US2] Integration test: default same-Project retrieval requires zero configuration (FR-004) — `apps/api/tests/agents/test_memory_isolation.py`.

### Implementation for User Story 2

- [X] T019 [US2] Implement API route (GET cross-project memory, always calling T005's grant-checked method) in `apps/api/src/agenith/agents/api/routes.py` (depends on T005, T015).

**Checkpoint**: Default isolation independently verified — no implementation beyond Phase 2's
repository layer is needed for isolation itself to hold (this phase mainly adds the route and its
tests).

---

## Phase 5: User Story 3 - Administrator grants and revokes explicit cross-project access (Priority: P2)

**Goal**: Grant lifecycle with logging and immediate revocation (FR-006–FR-009).

**Independent Test**: Create a grant, confirm cross-project read now succeeds and is logged; revoke,
confirm immediate denial.

### Tests for User Story 3 ⚠️

- [X] T020 [P] [US3] Integration test: create grant → 201, subsequent cross-project read succeeds and produces a `MemoryAccessLog` entry (FR-006, FR-007, SC-003) — `apps/api/tests/agents/test_grants.py`.
- [X] T021 [P] [US3] Integration test: revoke grant → subsequent cross-project read immediately returns `[]` again, no grace period (FR-008, SC-004, CHK003) — `apps/api/tests/agents/test_grants.py`.
- [X] T022 [P] [US3] Integration test (negative path): grant creation by an administrator lacking dual-scope authority → 403 (FR-009) — `apps/api/tests/agents/test_grants.py`.
- [X] T023 [P] [US3] Integration test (negative path): grant creation by a non-administrator → 403 (User Story 3 scenario 4) — `apps/api/tests/agents/test_tenant_isolation.py`.

### Implementation for User Story 3

- [X] T024 [US3] Implement `apps/api/src/agenith/agents/application/create_grant.py` — validates dual-scope administrator authority (FR-009) (depends on T006).
- [X] T025 [US3] Implement `apps/api/src/agenith/agents/application/revoke_grant.py` — sets `revoked_at`, not a hard delete (depends on T006).
- [X] T026 [US3] Wire `get_granted_cross_project_memory` (T005) to write a `MemoryAccessLog` row on every successful cross-project read (FR-007) (depends on T005, T019).
- [X] T027 [US3] Implement API routes (POST/DELETE/GET grants) in `apps/api/src/agenith/agents/api/routes.py` (depends on T024, T025, T019).
- [X] T028 [P] [US3] Implement `apps/web/src/features/agents/MemoryGrantPanel.tsx`.

**Checkpoint**: Grant lifecycle independently functional and testable, layered on Phase 4's
isolation foundation.

---

## Phase 6: User Story 4 - Authorized member manages memory retention (Priority: P3)

**Goal**: Retention policy and explicit deletion, uniform enforcement (FR-010–FR-012).

**Independent Test**: Set a short retention window, confirm expired records unretrievable
everywhere; delete a record, confirm immediately gone.

### Tests for User Story 4 ⚠️

- [X] T029 [P] [US4] Integration test: set retention policy → expired record excluded from same-Project retrieval (FR-011, SC-005) — `apps/api/tests/agents/test_retention.py`.
- [X] T030 [P] [US4] Integration test: expired record also excluded from grant-mediated cross-project retrieval (FR-011, User Story 4 scenario 3, CHK005) — `apps/api/tests/agents/test_retention.py`.
- [X] T031 [P] [US4] Integration test: explicit deletion → immediately unretrievable everywhere, auditable (FR-012, SC-005) — `apps/api/tests/agents/test_retention.py`.

### Implementation for User Story 4

- [X] T032 [US4] Implement `apps/api/src/agenith/agents/application/set_retention_policy.py` (depends on T006).
- [X] T033 [US4] Implement `apps/api/src/agenith/agents/application/delete_memory_record.py` — sets `deleted_at`, writes audit entry (depends on T006).
- [X] T034 [US4] Wire T005's both read methods to filter on `deleted_at IS NULL` AND retention-window evaluation uniformly (single shared filter function, CHK006) (depends on T005, T032, T033).
- [X] T035 [US4] Implement API routes (PUT retention-policy, DELETE record) in `apps/api/src/agenith/agents/api/routes.py` (depends on T032, T033, T027).
- [X] T036 [P] [US4] Implement `apps/web/src/features/agents/RetentionPolicyForm.tsx`.

**Checkpoint**: Retention and deletion independently functional and testable.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T037 [P] Add pt-BR/en-US translation keys for grant/retention UI strings in `apps/web/src/features/agents/i18n/messages.ts` (Constitution XIII).
- [X] T038 Full quickstart.md validation run (all 3 scenarios) against a local environment.
      Re-run as `scripts/validate/check_014_memory.py`; 20/20 checks pass — all 3 scenarios fully
      exercised for real, including provenance capture from a genuinely completed 012 agent run
      (no live AI provider needed: idea-analyst's steps complete without one), cross-project
      isolation before/after grant with no grace period on revoke, and retention/deletion
      immediacy on both the direct and cross-project read paths. Also stripped a stale `/api/`
      prefix throughout. No defects found.
- [X] T039 [P] API documentation review: confirm `contracts/project-memory-api.md` matches final route implementations exactly.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, verifies Phase 2's isolation
  via a route) → Phase 5 (US3, grants layer on Phase 4) → Phase 6 (US4, retention/deletion layer on
  Phase 3's records) → Phase 7 (Polish).
- US4 depends on US1's records existing but not on US2/US3 — could be implemented in parallel with
  Phase 4-5 if desired, though the suggested order keeps the isolation/grant story coherent first.

## Parallel Execution Examples

- Within Phase 2: T004, T006 in parallel (different files) after T002/T003 land.
- Within Phase 3: T009-T012 (all test files) in parallel.
- Within Phase 5: T020-T023 (all test files) in parallel.
- Within Phase 6: T029-T031 (all test files) in parallel.

## Suggested MVP Scope

User Story 1 + User Story 2 (Phases 3-4) together: memory recording with provenance, plus verified
default isolation. This is the smallest complete safety-critical slice — Story 1 alone (recording)
without Story 2's verified isolation would be an incomplete safety story given Constitution IV.
