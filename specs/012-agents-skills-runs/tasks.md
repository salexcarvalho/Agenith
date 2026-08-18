# Tasks: Agents, Skills & Runs

**Input**: Design documents from `/specs/012-agents-skills-runs/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/agents-runs-api.md](contracts/agents-runs-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 10 scenarios (no write capability exists,
catalog immutability, enablement gates run start, disable doesn't abort in-flight runs, delegation
permission boundary, delegation respects enablement, cross-project memory isolation, full timeline
inspectability, tenant isolation, audit completeness). Not optional.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P1/P2/P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

One new backend module: `apps/api/src/agenith/agents/{api,application,domain,infrastructure}/`.
Tests in `apps/api/tests/agents/`. One new frontend feature directory:
`apps/web/src/features/agents/`. Authorization extends 004's capability matrix.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New module skeleton.

- [X] T001 [P] Create module skeleton `apps/api/src/agenith/agents/{api,application,domain,infrastructure}/__init__.py`.
- [X] T002 [P] Create test directory `apps/api/tests/agents/__init__.py`.
- [X] T003 [P] Create frontend feature directory `apps/web/src/features/agents/` with `i18n/messages.ts` scaffold.

**Checkpoint**: Module trees exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Catalog registry, tables, and extended capability matrix every user story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [X] T004 Implement `apps/api/src/agenith/agents/domain/catalog.py` — the fixed 11-agent registry (PRD §13 names) with skills, each skill `risk_class` hard-set to `READ` or `GENERATE` only (FR-001, FR-014, research.md Decision 1). No database table.
- [X] T005 Define SQLAlchemy ORM models for `AgentEnablement`, `AgentRun`, `Step`, `Artifact` in `apps/api/src/agenith/agents/infrastructure/models.py` per data-model.md.
- [X] T006 Generate the Alembic migration `apps/api/migrations/versions/<rev>_agents_runs_tables.py` creating all 4 tables from T005 (depends on T005).
- [X] T007 [P] Implement `apps/api/src/agenith/agents/domain/entities.py` (dataclasses) and `apps/api/src/agenith/agents/domain/errors.py` (`AgentNotEnabled`, `DelegationTargetNotEnabled`, `UnknownAgent`), framework-free (Constitution VII).
- [X] T008 Extend `apps/api/src/agenith/memberships/domain/capability_matrix.py` (004, following 006-011's precedent) with `agent:enable`, `agent:run`, `agent:run:view` capabilities — additive only.
- [X] T009 Implement `apps/api/src/agenith/agents/infrastructure/repository.py` — CRUD for all 4 entities (depends on T005).
- [X] T009a Implement `apps/api/src/agenith/agents/application/record_audit_entry.py` — writes an audit entry (actor, action, target agent/run, timestamp) for enable/disable/run-start actions (FR-018), reusing 004's `AuthorizationAuditEvent`-adjacent pattern extended per this module's own scope (mirrors 006/007's per-domain audit-scoping precedent — a new `AgentAuditEvent`-style record if the existing audit table's scope doesn't fit, decided at implementation time) (depends on T009).

### Foundational tests

- [X] T010 [P] Structural test in `apps/api/tests/agents/test_no_write_capability.py` — reflects over every function in `apps/api/src/agenith/agents/application/` and asserts none imports or calls a write method (create/update/delete) belonging to any other module's repository (FR-014, SC-001, CHK001).
- [X] T011 [P] Unit test in `apps/api/tests/agents/test_catalog.py` — confirms all 11 agents present, every skill's `risk_class` is READ or GENERATE, no route exists to mutate the catalog (FR-002, CHK002's "absence of route" framing).
- [X] T012 [P] Unit tests for capability matrix extension in `apps/api/tests/agents/test_capabilities.py`.
- [X] T013 Migration test in `apps/api/tests/test_migrations.py` (extends 002-011's pattern) asserting all 4 tables exist with correct constraints, downgrade cleanly reverses (depends on T006).

**Checkpoint**: Foundation ready — catalog, structural write-boundary, and capability extension
testable in isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Authorized member enables an agent/skill for their Project (Priority: P1) 🎯 MVP

**Goal**: Enable/disable with catalog validation (FR-001–FR-005).

**Independent Test**: Enable a built-in agent, confirm availability; disable, confirm unavailable.

### Tests for User Story 1 ⚠️

- [X] T014 [P] [US1] Integration test: enable a catalog agent → 200, appears available (FR-003) — `apps/api/tests/agents/test_enablement.py`.
- [X] T015 [P] [US1] Integration test: disable → 200, no longer available for new runs (FR-005) — `apps/api/tests/agents/test_enablement.py`.
- [X] T016 [P] [US1] Integration test (negative path): enable an `unknown_agent` id → 400 (FR-002, User Story 1 scenario 3) — `apps/api/tests/agents/test_enablement.py`.
- [X] T017 [P] [US1] Integration test (negative path — tenant isolation): non-authorized user enable attempt → 403/404 — `apps/api/tests/agents/test_tenant_isolation.py`.

### Implementation for User Story 1

- [X] T018 [US1] Implement `apps/api/src/agenith/agents/application/enable_agent.py` and `disable_agent.py` — validates `agent_id` against T004's catalog, calls T009a's audit recorder (depends on T004, T009, T009a).
- [X] T019 [US1] Implement API routes (GET catalog, GET/PATCH enablements) in `apps/api/src/agenith/agents/api/routes.py`, wired to `get_current_session` + capability checks (depends on T018, T008).
- [X] T020 [P] [US1] Implement `apps/web/src/features/agents/AgentCatalogList.tsx` — enable/disable UI.

**Checkpoint**: Agent enablement independently functional and testable.

---

## Phase 4: User Story 2 - Authorized member starts an agent run and inspects it end-to-end (Priority: P1)

**Goal**: Run start + full timeline inspection (FR-006–FR-011).

**Independent Test**: Start a run, confirm steps/artifacts/usage populate, confirm inspectable
during and after execution by any authorized member.

### Tests for User Story 2 ⚠️

- [X] T021 [P] [US2] Integration test: start run against enabled agent → 201, `AgentRun` created (FR-006) — `apps/api/tests/agents/test_start_run.py`.
- [X] T022 [P] [US2] Integration test (negative path): start run against disabled/non-enabled agent → 400 `agent_not_enabled` (FR-004) — `apps/api/tests/agents/test_start_run.py`.
- [X] T023 [P] [US2] Integration test: run completion produces full inspectable timeline (steps, artifacts, usage link, outcome) (FR-007, FR-008, FR-009, FR-010, SC-002) — `apps/api/tests/agents/test_run_timeline.py`.
- [X] T024 [P] [US2] Integration test: a Project member other than the requester can view the same timeline (FR-010) — `apps/api/tests/agents/test_run_timeline.py`.
- [X] T025 [P] [US2] Integration test: disabling an agent mid-run does not abort the in-flight run (FR-005, Edge Cases) — `apps/api/tests/agents/test_enablement.py`.
- [X] T026 [P] [US2] Integration test (negative path — tenant isolation): non-member view run → 404 (FR-011) — `apps/api/tests/agents/test_tenant_isolation.py`.
- [X] T027 [P] [US2] Integration test: every enable/disable/run-start produces an audit entry (FR-018, SC-004) — `apps/api/tests/agents/test_audit_trail.py`.

### Implementation for User Story 2

- [X] T028 [US2] Implement `apps/api/src/agenith/agents/application/start_run.py` — validates enablement (T018), creates `AgentRun`, calls T009a's audit recorder (depends on T009, T018, T009a).
- [X] T029 [US2] Implement `apps/api/src/agenith/agents/application/execute_step.py` — invokes 011's gateway for `gateway_call` steps, records `Step`/`Artifact`, links `usage_record_id` (FR-009) (depends on T009).
- [X] T030 [US2] Implement `apps/api/src/agenith/agents/application/get_run_timeline.py` (depends on T009).
- [X] T031 [US2] Implement API routes (POST/GET run, GET run list) in `apps/api/src/agenith/agents/api/routes.py` (depends on T028-T030, T019).
- [X] T032 [P] [US2] Implement `apps/web/src/features/agents/StartRunForm.tsx` and `RunTimeline.tsx` (depends on T020).

**Checkpoint**: Run start and inspection independently functional and testable, layered on Phase
3's enablement foundation.

---

## Phase 5: User Story 3 - Orchestrator suggests delegation to a specialized agent (Priority: P2)

**Goal**: Visible delegation steps, permission/enablement boundaries (FR-012–FR-013).

**Independent Test**: Start an Orchestrator run suited to delegation, confirm a visible delegation
Step, confirm permission/enablement boundaries hold.

### Tests for User Story 3 ⚠️

- [X] T033 [P] [US3] Integration test: Orchestrator run delegates → visible `Step` with `kind: delegation` (FR-007, User Story 3 scenario 1) — `apps/api/tests/agents/test_orchestrator.py`.
- [X] T034 [P] [US3] Integration test: delegated sub-step executes strictly within original requester's permissions (FR-012, CHK004) — `apps/api/tests/agents/test_orchestrator.py`.
- [X] T035 [P] [US3] Integration test (negative path): delegation to a non-enabled agent unavailable (FR-013) — `apps/api/tests/agents/test_orchestrator.py`.

### Implementation for User Story 3

- [X] T036 [US3] Implement `apps/api/src/agenith/agents/domain/orchestrator.py` — delegation-suggestion logic, direct function calls only (research.md Decision 3), checks target enablement (T018) before delegating, passes through the exact requester/Project context received (depends on T004, T018).
- [X] T037 [US3] Wire `orchestrator.py` into `execute_step.py` (T029) for Orchestrator-targeted runs (depends on T036, T029).

**Checkpoint**: Delegation independently functional and testable, layered on Phase 4's run
execution.

---

## Phase 6: User Story 4 - Agent run reads Project memory without cross-project leakage (Priority: P3)

**Goal**: Per-Project memory read hook, structural isolation (FR-016–FR-017).

**Independent Test**: Start runs in two different Projects, confirm each run's context summary only
reflects its own Project.

### Tests for User Story 4 ⚠️

- [X] T038 [P] [US4] Integration test: run in Project A never includes Project B content in context summary, multi-Project fixtures (FR-016, SC-003, CHK006) — `apps/api/tests/agents/test_memory_isolation.py`.
- [X] T039 [P] [US4] Integration test: run's context summary is visible to an authorized inspector, not only final output (FR-017) — `apps/api/tests/agents/test_run_timeline.py`.

### Implementation for User Story 4

- [X] T040 [US4] Implement `apps/api/src/agenith/agents/application/build_project_context.py` — reads only `project_id`-scoped data (e.g., 006's Ideas for that Project), no cross-Project query path exists in this function (FR-016, structural per CHK006) (depends on T009).
- [X] T041 [US4] Wire `build_project_context.py` into `start_run.py`/`execute_step.py` (T028/T029), recording the context summary on `AgentRun` for FR-017 (depends on T040, T028, T029).

**Checkpoint**: Memory isolation independently functional and testable.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T042 [P] Add pt-BR/en-US translation keys for all agents/runs UI strings in `apps/web/src/features/agents/i18n/messages.ts` (Constitution XIII).
- [X] T043 Full quickstart.md validation run (all 4 scenarios) against a local environment.
      Re-run as `scripts/validate/check_012_agents.py`; 26/26 checks pass, all 4 scenarios fully
      exercised (catalog, enable/disable + unknown/disabled rejections, run creation and timeline
      with cross-member read + tenant-isolation 404, orchestrator delegation step visible in the
      timeline, cross-project memory isolation). No AI provider credential was configured for
      the test Workspace, so `resolve_default_model` finds nothing and no live third-party call
      is made — runs still execute synchronously and reach a real terminal status, proving the
      run/step/artifact plumbing end-to-end without needing a live model. No defects found.
- [X] T044 [P] API documentation review: confirm `contracts/agents-runs-api.md` matches final route implementations exactly.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, builds on Phase 3's
  enablement) → Phase 5 (US3, builds on Phase 4's run execution) → Phase 6 (US4, builds on Phase
  4's run execution) → Phase 7 (Polish).
- US3 and US4 (both layered on Phase 4) have no dependency on each other and MAY be implemented in
  either order or in parallel once Phase 4 is complete.

## Parallel Execution Examples

- Within Phase 2: T007, T008 in parallel (different files) after T004-T006 land.
- Within Phase 3: T014-T017 (all test files) in parallel.
- Within Phase 4: T021-T027 (all test files) in parallel.
- Phase 5 and Phase 6 MAY proceed in parallel (different files, both depend only on Phase 4).

## Suggested MVP Scope

User Story 1 + User Story 2 (Phases 3-4) together: enable an agent, start a run, inspect its full
timeline. This is the smallest complete, independently valuable slice — Story 1 alone has no
runnable value, and Story 2 requires Story 1's enablement gate to exist first.
