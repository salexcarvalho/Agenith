# Tasks: Boards & Tasks

**Input**: Design documents from `/specs/007-boards-tasks/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/boards-tasks-api.md](contracts/boards-tasks-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 8 scenarios (multi-board isolation,
ordered concurrency-safe movement, WIP-limit enforcement, column-delete block, dependency-cycle
rejection, cross-project Idea-link rejection, human-reporter requirement, tenant isolation). Not
optional.

**Organization**: Tasks grouped by user story (US1–US5, per spec.md priorities P1/P1/P1/P2/P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4/US5, or blank for Setup/Foundational/Polish

## Path Conventions

Two new modules: `apps/api/src/agenith/boards/{api,application,domain,infrastructure}/` and
`apps/api/src/agenith/tasks/{api,application,domain,infrastructure}/`. Tests in
`apps/api/tests/{boards,tasks}/`. Authorization extends 004's capability matrix.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New module skeletons.

- [X] T001 [P] Create module skeleton `apps/api/src/agenith/boards/{api,application,domain,infrastructure}/__init__.py`.
- [X] T002 [P] Create module skeleton `apps/api/src/agenith/tasks/{api,application,domain,infrastructure}/__init__.py`.
- [X] T003 [P] Create test directories `apps/api/tests/{boards,tasks}/__init__.py`.

**Checkpoint**: Module trees exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, ordering helper, cycle detection, and extended capability matrix every user
story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–7.

- [X] T004 Define SQLAlchemy ORM models for `Board`, `Column` in `apps/api/src/agenith/boards/infrastructure/models.py` per data-model.md.
- [X] T005 Define SQLAlchemy ORM models for `Task`, `TaskAssignee`, `TaskChecklistItem`, `TaskComment`, `TaskDependency`, `TaskAttachmentRef`, `TaskGithubRef`, `TaskSpecRef` in `apps/api/src/agenith/tasks/infrastructure/models.py` per data-model.md.
- [X] T006 Generate the Alembic migration `apps/api/migrations/versions/<rev>_boards_tasks_tables.py` creating all tables from T004/T005 (depends on T004, T005).
- [X] T007 [P] Implement `apps/api/src/agenith/tasks/domain/ordering.py` — fractional-position rank helper (`rank_between(a, b) -> str`) shared by Task-in-column and checklist-item ordering (research.md Decision 1).
- [X] T008 [P] Implement `apps/api/src/agenith/boards/domain/entities.py` (Board, Column) and `apps/api/src/agenith/boards/domain/errors.py` (`ColumnHasTasks`, etc.), framework-free (Constitution VII).
- [X] T009 [P] Implement `apps/api/src/agenith/tasks/domain/entities.py` (Task, TaskChecklistItem, TaskComment, TaskDependency dataclasses) and `apps/api/src/agenith/tasks/domain/errors.py` (`WipLimitExceeded`, `StalePosition`, `DependencyCycle`, `CrossProjectIdeaLink`).
- [X] T010 [P] Implement `apps/api/src/agenith/tasks/domain/dependency_graph.py` — cycle-detection traversal over a Project's `TaskDependency` edges (research.md Decision 3), pure function, no DB access.
- [X] T011 Extend `apps/api/src/agenith/memberships/domain/capability_matrix.py` (004, following 006's precedent) with Board/Task capabilities (`board:create`, `board:edit`, `task:create`, `task:edit`, `task:move`, `task:comment`) mapped onto existing Project roles — additive only.
- [X] T012 Implement `apps/api/src/agenith/boards/infrastructure/repository.py` — Board/Column CRUD, `count_tasks_in_column(column_id)` (depends on T004).
- [X] T013 Implement `apps/api/src/agenith/tasks/infrastructure/repository.py` — CRUD for all Task-related models, `move_task_with_optimistic_lock(task_id, expected_position, expected_column_id, new_column_id, new_position)` implementing FR-008/FR-009's atomic check-and-move (depends on T005, T007).

### Foundational tests

- [X] T014 [P] Unit tests for `ordering.py` in `apps/api/tests/tasks/test_ordering.py` — rank-between produces correctly-sortable values across repeated insertions.
- [X] T015 [P] Unit tests for `dependency_graph.py` in `apps/api/tests/tasks/test_dependency_graph.py` — direct 2-node cycles rejected, longer N-node cycles rejected (FR-012's any-length requirement), non-cyclic graphs accepted.
- [X] T016 [P] Unit tests for capability matrix extension in `apps/api/tests/boards/test_capabilities.py` and `apps/api/tests/tasks/test_capabilities.py`.
- [X] T017 Migration test in `apps/api/tests/test_migrations.py` (extends 002-006's pattern) asserting all Board/Task tables exist with correct constraints, downgrade cleanly reverses (depends on T006).

**Checkpoint**: Foundation ready — ordering, cycle detection, and capability extension testable in
isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Project member manages multiple boards (Priority: P1) 🎯 MVP

**Goal**: Board creation with default column template, column management, delete-block (FR-001–FR-004).

**Independent Test**: Create a Board, confirm default columns, rename/reorder columns.

### Tests for User Story 1 ⚠️

- [X] T018 [P] [US1] Integration test: create Board → 201, 5 default columns in order — `apps/api/tests/boards/test_create_board.py`.
- [X] T019 [P] [US1] Integration test: rename/reorder columns, set WIP limit → 200, persisted — `apps/api/tests/boards/test_manage_columns.py`.
- [X] T020 [P] [US1] Integration test: two Boards in the same Project are independent — a Task query on Board A never returns Board B's Tasks (SC-001) — `apps/api/tests/boards/test_multi_board_isolation.py`.
- [X] T021 [P] [US1] Integration test (negative path): delete a Column containing Tasks → 409 `column_has_tasks` with count — `apps/api/tests/boards/test_manage_columns.py`.
- [X] T022 [P] [US1] Integration test (negative path — tenant isolation): non-member attempts Board create → 404 — `apps/api/tests/boards/test_tenant_isolation.py`.

### Implementation for User Story 1

- [X] T023 [US1] Implement `apps/api/src/agenith/boards/application/create_board.py` — validates `board:create` capability, creates Board + 5 default Columns transactionally (depends on T011, T012).
- [X] T024 [US1] Implement `apps/api/src/agenith/boards/application/manage_columns.py` — rename/reorder/WIP-limit update, delete with `count_tasks_in_column` block (T012) (depends on T011, T012).
- [X] T025 [US1] Add `POST /projects/{project_id}/boards`, `GET /projects/{project_id}/boards`, `PATCH /boards/{id}/columns`, `DELETE /boards/{id}/columns/{column_id}` routes per contracts/boards-tasks-api.md, wired to T023/T024 (depends on T023, T024).

**Checkpoint**: User Story 1 independently functional — Board/column management complete and tested.

---

## Phase 4: User Story 2 - Project member creates and manages tasks (Priority: P1) 🎯 MVP

**Goal**: Task CRUD with core attributes (FR-005, FR-006).

**Independent Test**: Create a Task with title/attributes, confirm retrievable, edit attributes.

### Tests for User Story 2 ⚠️

- [X] T026 [P] [US2] Integration test: create Task → 201, DRAFT column placement, reporter/timestamps recorded — `apps/api/tests/tasks/test_create_task.py`.
- [X] T027 [P] [US2] Integration test: edit title/description/priority/assignees/due_date/labels → 200, persisted — `apps/api/tests/tasks/test_update_task.py`.
- [X] T028 [P] [US2] Integration test (negative path): empty/over-max title → 422 — `apps/api/tests/tasks/test_create_task.py`.
- [X] T029 [P] [US2] Integration test: assignee's Project membership revoked (004) → Task retains historical assignee attribution, revoked user cannot act on it — `apps/api/tests/tasks/test_revoked_assignee_retention.py`.
- [X] T030 [P] [US2] Integration test (negative path — human reporter, SC-005): no code path exists to create a Task without an authenticated reporter — `apps/api/tests/tasks/test_create_task.py`.

### Implementation for User Story 2

- [X] T031 [US2] Implement `apps/api/src/agenith/tasks/application/create_task.py` — validates `task:create` capability, validates title, creates Task with `reporter_id` = caller, assigns initial position via `ordering.py` (T007) (depends on T007, T011, T013).
- [X] T032 [US2] Implement `apps/api/src/agenith/tasks/application/update_task.py` — validates `task:edit` capability, updates attributes and `TaskAssignee` rows (depends on T011, T013).
- [X] T033 [US2] Add `POST /boards/{id}/tasks`, `GET /tasks/{id}`, `PATCH /tasks/{id}` routes per contracts/boards-tasks-api.md, wired to T031/T032 (depends on T031, T032).

**Checkpoint**: User Stories 1 AND 2 independently functional.

---

## Phase 5: User Story 3 - Project member moves tasks between columns and boards (Priority: P1) 🎯 MVP

**Goal**: Concurrency-safe, WIP-limit-respecting Task movement/reordering (FR-007–FR-009).

**Independent Test**: Move a Task, confirm ordered position; two simultaneous conflicting moves
resolve deterministically without data loss.

### Tests for User Story 3 ⚠️

- [X] T034 [P] [US3] Integration test: move Task to a different column → 200, position updated — `apps/api/tests/tasks/test_move_task.py`.
- [X] T035 [P] [US3] Integration test: reorder Tasks within a column → new relative order persisted and correctly sorted (SC-002) — `apps/api/tests/tasks/test_move_task.py`.
- [X] T036 [P] [US3] Integration test (negative path — WIP limit, FR-008 atomicity): move into an at-capacity column → 409 `wip_limit_exceeded`; two simultaneous moves into a limit-1 column — exactly one succeeds — `apps/api/tests/tasks/test_wip_limit.py`.
- [X] T037 [P] [US3] Integration test (negative path — concurrency, FR-009/SC-003): two simultaneous conflicting move requests on the same Task — one succeeds, the other is rejected as stale (not silently overwritten or merged) — `apps/api/tests/tasks/test_concurrent_moves.py`.
- [X] T038 [P] [US3] Integration test: lowering a column's WIP limit below its current Task count does not force any correction on existing Tasks — `apps/api/tests/tasks/test_wip_limit.py`.

### Implementation for User Story 3

- [X] T039 [US3] Implement `apps/api/src/agenith/tasks/application/move_task.py` — validates `task:move` capability, atomically checks WIP limit + moves via `move_task_with_optimistic_lock` (T013), raising `WipLimitExceeded`/`StalePosition` on failure (depends on T007, T011, T013).
- [X] T040 [US3] Add `POST /tasks/{id}/move` route per contracts/boards-tasks-api.md, wired to T039 (depends on T039).

**Checkpoint**: User Stories 1, 2 AND 3 independently functional — MVP reached (Board/Task/movement
core complete and tested).

---

## Phase 6: User Story 4 - Team collaborates via checklists, comments, and dependencies (Priority: P2)

**Goal**: Checklist, flat comments, cycle-checked dependencies, merged activity history
(FR-010–FR-013).

**Independent Test**: Add checklist items, comment, declare a dependency, confirm activity history
shows all chronologically.

### Tests for User Story 4 ⚠️

- [X] T041 [P] [US4] Integration test: add/complete checklist item → 200/201, persisted — `apps/api/tests/tasks/test_checklist.py`.
- [X] T042 [P] [US4] Integration test: add/edit/delete comment (flat, author-only edit/delete) — `apps/api/tests/tasks/test_comments.py`.
- [X] T043 [P] [US4] Integration test: declare a valid dependency → 201, visible on both Tasks — `apps/api/tests/tasks/test_dependencies.py`.
- [X] T044 [P] [US4] Integration test (negative path — cycle): declare a dependency that would create a direct or N-node cycle → 409 `dependency_cycle` — `apps/api/tests/tasks/test_dependencies.py`.
- [X] T045 [P] [US4] Integration test: activity history merges moves, checklist changes, comments, and dependencies into one chronological timeline — `apps/api/tests/tasks/test_activity_history.py`.
- [X] T046 [P] [US4] Integration test (negative path — tenant isolation): non-member → 404 on checklist/comment/dependency/history access — `apps/api/tests/tasks/test_tenant_isolation.py`.

### Implementation for User Story 4

- [X] T047 [US4] Implement `apps/api/src/agenith/tasks/application/manage_checklist.py` — add/edit/complete checklist items via `ordering.py` (T007) (depends on T007, T011, T013).
- [X] T048 [US4] Implement `apps/api/src/agenith/tasks/application/add_comment.py`, `edit_comment.py`, `delete_comment.py` — mirrors 006's `IdeaComment` application pattern (depends on T011, T013).
- [X] T049 [US4] Implement `apps/api/src/agenith/tasks/application/declare_dependency.py` — validates `dependency_graph.py` (T010) before creating a `TaskDependency` row (depends on T010, T011, T013).
- [X] T050 [US4] Implement `apps/api/src/agenith/tasks/application/get_activity_history.py` — merges moves/checklist/comments/dependencies sorted by timestamp, mirrors 006's `get_activity_history.py` pattern (depends on T013).
- [X] T051 [US4] Add `POST /tasks/{id}/checklist`, `PATCH .../checklist/{item_id}`, comment routes, `POST /tasks/{id}/dependencies`, `GET /tasks/{id}/activity` routes per contracts/boards-tasks-api.md, wired to T047-T050 (depends on T047, T048, T049, T050).

**Checkpoint**: User Stories 1–4 independently functional — full collaboration layer complete.

---

## Phase 7: User Story 5 - Idea converts into a linked task (Priority: P3)

**Goal**: Optional Task-Idea link, same-Project enforced (FR-014).

**Independent Test**: Create a Task referencing an Idea in the same Project; cross-Project link
attempt rejected.

### Tests for User Story 5 ⚠️

- [X] T052 [P] [US5] Integration test: create Task with `idea_id` referencing a same-Project Idea → 201, link visible — `apps/api/tests/tasks/test_idea_link.py`.
- [X] T053 [P] [US5] Integration test (negative path): `idea_id` referencing an Idea in a different Project → 409 `cross_project_idea_link` — `apps/api/tests/tasks/test_idea_link.py`.

### Implementation for User Story 5

- [X] T054 [US5] Extend `create_task.py` (T031) to accept and validate `idea_id` (same-`project_id` check, research.md Decision 2) (depends on T031).

**Checkpoint**: All 5 user stories independently functional — full Boards & Tasks feature complete.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories.

- [X] T055 Run `ruff check` and `mypy` across the `boards`/`tasks` modules, fix findings.
- [X] T056 Run quickstart.md validation end-to-end against `make dev-up` (all 5 scenario groups).
      Re-run as `scripts/validate/check_007_boards_tasks.py`; 27/27 checks pass (default 5-column
      template, WIP limits, checklist/comments/dependencies with cycle detection, merged activity
      timeline, idea link with cross-project rejection, tenant-isolation 404). One doc-only
      finding: quickstart.md's `PATCH /boards/{id}/columns` example omitted the required `name`
      field (contracts/boards-tasks-api.md always required it — a partial update by `id`, but
      each listed item is a full record, not a sparse patch); the code was already correct, the
      example was under-specified. Fixed the example in quickstart.md.
- [X] T057 [P] Schema test: `TaskAttachmentRef`/`TaskGithubRef`/`TaskSpecRef` tables exist with only `id`/`task_id`/`created_at`, zero rows written by this feature's own code (SC-006 structural review) — `apps/api/tests/tasks/test_structural_refs_schema.py`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories.
- **User Stories (Phase 3–7)**: All depend on Foundational completion.
  - US1 (Phase 3) has no dependency on other stories.
  - US2 (Phase 4) needs a Board+Column to exist (US1's data shape, not its endpoints) to be
    testable — implementable right after Foundational using fixtures.
  - US3 (Phase 5) depends on Tasks existing (US2) to move.
  - US4 (Phase 6) depends on Tasks existing (US2); dependencies (FR-012) need ≥2 Tasks.
  - US5 (Phase 7) depends on US2 (Task creation) and 006's Idea existing — smallest, sequenced
    last.
- **Polish (Phase 8)**: Depends on all 5 user stories being complete.

### Within Each User Story

- Tests MUST be written and FAIL before implementation.
- Domain/repository (Foundational) before application services.
- Application services before routes.
- Story complete before moving to next priority.

### Parallel opportunities

- Foundational domain tasks (T007–T010) run in parallel.
- All [P]-marked test tasks within a user story phase run in parallel.
- US1 and US2 can be staffed partially in parallel once Foundational is done (US2 only needs
  Foundational's Column data shape, not US1's endpoints).

---

## Implementation Strategy

### MVP First (User Stories 1 + 2 + 3)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories).
3. Complete Phase 3: User Story 1 (Boards/columns).
4. Complete Phase 4: User Story 2 (Task CRUD).
5. Complete Phase 5: User Story 3 (movement) — together these deliver a fully usable kanban board,
   this feature's core value.
6. **STOP and VALIDATE**: quickstart.md scenarios 1–3 pass independently.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → test independently (Boards/columns).
3. US2 → test independently (Tasks).
4. US3 → test independently (movement, concurrency-safe) — MVP reached.
5. US4 → test independently (collaboration).
6. US5 → test independently (Idea link) — full feature complete.
