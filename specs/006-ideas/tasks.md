# Tasks: Ideas

**Input**: Design documents from `/specs/006-ideas/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/ideas-api.md](contracts/ideas-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 7 scenarios (no-transition-without-actor,
invalid-transition-matrix, terminal-immutability, concurrent-transition-race,
comment-edit-leaves-trace, tenant-isolation, revoked-author-retention). Not optional.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P1/P2/P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

New module: `apps/api/src/agenith/ideas/{api,application,domain,infrastructure}/`. Tests in
`apps/api/tests/ideas/`. Authorization extends 004's `memberships/domain/capability_matrix.py`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New module skeleton.

- [X] T001 [P] Create module skeleton `apps/api/src/agenith/ideas/{api,application,domain,infrastructure}/__init__.py`.
- [X] T002 [P] Create test directory `apps/api/tests/ideas/__init__.py`.

**Checkpoint**: Module tree exists.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, lifecycle state machine, and the extended capability matrix every user story
depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [X] T003 Define SQLAlchemy ORM models for `Idea`, `IdeaTransition`, `IdeaComment`, `IdeaValidationArtifact` in `apps/api/src/agenith/ideas/infrastructure/models.py` per data-model.md.
- [X] T004 Generate the Alembic migration `apps/api/migrations/versions/<rev>_ideas_tables.py` creating the 4 tables (depends on T003).
- [X] T005 [P] Implement `apps/api/src/agenith/ideas/domain/entities.py` — framework-free Idea/IdeaTransition/IdeaComment dataclasses (Constitution VII).
- [X] T006 [P] Implement `apps/api/src/agenith/ideas/domain/lifecycle_state_machine.py` — the exact transition graph from spec.md's FR-004, a `validate_transition(from_state, to_state) -> None` raising a domain error on any edge not in the graph, mirroring 004's `invitation_state_machine.py` pattern (research.md Decision 1).
- [X] T007 [P] Implement `apps/api/src/agenith/ideas/domain/errors.py` — `InvalidTransition`, `IdeaNotFound`, `TerminalStateImmutable`, `ConcurrentTransitionConflict`.
- [X] T008 Extend `apps/api/src/agenith/memberships/domain/capability_matrix.py` (004) with Idea capabilities (`idea:create`, `idea:edit`, `idea:transition`, `idea:comment`, `idea:archive`) mapped onto existing Project roles (research.md Decision 2) — coordinate with 004's matrix shape, additive only.
- [X] T009 Implement `apps/api/src/agenith/ideas/infrastructure/repository.py` — CRUD for all 4 models, plus `transition_with_optimistic_lock(idea_id, expected_from_state, to_state, actor_id, rationale)` implementing FR-012's `WHERE state = :expected` pattern (depends on T003).

### Foundational tests

- [X] T010 [P] Unit tests for `lifecycle_state_machine.py` in `apps/api/tests/ideas/test_lifecycle_state_machine.py` — every valid edge from FR-004's graph succeeds; every other (from, to) pair in the full 9-state cross product is rejected (SC-002's representative negative-path matrix).
- [X] T011 [P] Unit tests for capability matrix extension in `apps/api/tests/ideas/test_capabilities.py` — Idea capabilities resolve correctly per Project role, fail-closed for undefined combinations (consistent with 004's fail-closed default).
- [X] T012 Migration test in `apps/api/tests/test_migrations.py` (extends 002-005's pattern) asserting the 4 Idea tables exist with correct constraints, downgrade cleanly reverses (depends on T004).

**Checkpoint**: Foundation ready — state machine and capability extension testable in isolation,
user story implementation can begin.

---

## Phase 3: User Story 1 - Project member creates and develops an idea (Priority: P1) 🎯 MVP

**Goal**: Idea creation and editing in DRAFT state (FR-001–FR-003).

**Independent Test**: A Project member creates an Idea with title/description; it exists in DRAFT,
attributed to them, editable by them.

### Tests for User Story 1 ⚠️

- [X] T013 [P] [US1] Integration test: create Idea → 201, DRAFT state, author/timestamps recorded — `apps/api/tests/ideas/test_create_idea.py`.
- [X] T014 [P] [US1] Integration test: edit title/description/tags on a DRAFT Idea → 200, persisted — `apps/api/tests/ideas/test_update_idea.py`.
- [X] T015 [P] [US1] Integration test (negative path): empty or over-max-length title → 422 — `apps/api/tests/ideas/test_create_idea.py`.
- [X] T016 [P] [US1] Integration test (negative path — tenant isolation): user with no Project membership attempts create → 404 — `apps/api/tests/ideas/test_tenant_isolation.py`.

### Implementation for User Story 1

- [X] T017 [US1] Implement `apps/api/src/agenith/ideas/application/create_idea.py` — validates `idea:create` capability (T008), validates title, creates Idea in DRAFT (T009) (depends on T008, T009).
- [X] T018 [US1] Implement `apps/api/src/agenith/ideas/application/update_idea.py` — validates `idea:edit` capability, rejects if Idea is in a terminal state, updates title/description/tags (depends on T008, T009).
- [X] T019 [US1] Add `POST /projects/{project_id}/ideas`, `GET /projects/{project_id}/ideas`, `GET /ideas/{id}`, `PATCH /ideas/{id}` routes to `apps/api/src/agenith/ideas/api/router.py` per contracts/ideas-api.md, wired to T017/T018 (depends on T017, T018).

**Checkpoint**: User Story 1 independently functional — Idea creation/editing complete and tested.

---

## Phase 4: User Story 2 - Idea moves through its lifecycle with human decisions at each transition (Priority: P1) 🎯 MVP

**Goal**: The full lifecycle state machine with actor/timestamp/rationale recording and concurrency
safety (FR-004–FR-007, FR-012, FR-013).

**Independent Test**: Move an Idea through several consecutive valid transitions, confirming
actor/timestamp attribution; an invalid transition is rejected.

### Tests for User Story 2 ⚠️

- [X] T020 [P] [US2] Integration test: DRAFT→PROPOSED→IN_REVIEW→APPROVED sequence, each transition recorded with actor/timestamp, optional rationale on APPROVED — `apps/api/tests/ideas/test_lifecycle_transitions.py`.
- [X] T021 [P] [US2] Integration test: IN_REVIEW→REJECTED → terminal, subsequent transition attempt → 409 — `apps/api/tests/ideas/test_lifecycle_transitions.py`.
- [X] T022 [P] [US2] Integration test: any non-terminal state → ARCHIVED succeeds (FR-006) — `apps/api/tests/ideas/test_lifecycle_transitions.py`.
- [X] T023 [P] [US2] Integration test (negative path): DRAFT→APPROVED directly (skipping states) → 409 `invalid_transition` — `apps/api/tests/ideas/test_lifecycle_transitions.py`.
- [X] T024 [P] [US2] Integration test (negative path — terminal immutability): transition attempted from DONE/REJECTED/ARCHIVED → 409 — `apps/api/tests/ideas/test_lifecycle_transitions.py`.
- [X] T025 [P] [US2] Integration test (negative path — concurrency, FR-012): two simulated concurrent transition requests from the same state — exactly one succeeds, the other receives 409 reflecting the changed state — `apps/api/tests/ideas/test_concurrent_transitions.py`.
- [X] T026 [P] [US2] Integration test: no code path exists to create an `IdeaTransition` without an authenticated actor (FR-007) — attempt via the repository layer directly confirms `actor_user_id` is a NOT NULL constraint, not just an application-layer convention — `apps/api/tests/ideas/test_lifecycle_transitions.py`.

### Implementation for User Story 2

- [X] T027 [US2] Implement `apps/api/src/agenith/ideas/application/transition_idea.py` — validates `idea:transition` capability (T008), validates the transition via `lifecycle_state_machine.py` (T006), calls `transition_with_optimistic_lock` (T009), creates `IdeaTransition` row with actor/timestamp/rationale (depends on T006, T008, T009).
- [X] T028 [US2] Add `POST /ideas/{id}/transition` route per contracts/ideas-api.md, wired to T027 (depends on T027).

**Checkpoint**: User Stories 1 AND 2 independently functional — MVP reached (core human-owned
lifecycle complete and tested).

---

## Phase 5: User Story 3 - Team collaborates on an idea via comments and sees its history (Priority: P2)

**Goal**: Comments (flat, no threading) and merged chronological activity history (FR-009–FR-011).

**Independent Test**: Two members exchange comments; a third views the activity history and sees
all comments and transitions in chronological order.

### Tests for User Story 3 ⚠️

- [X] T029 [P] [US3] Integration test: add comment → 201, visible to other Project members — `apps/api/tests/ideas/test_comments.py`.
- [X] T030 [P] [US3] Integration test: edit/delete own comment → 200, `edited_at`/`deleted_at` set; another user's attempt → 403 — `apps/api/tests/ideas/test_comments.py`.
- [X] T031 [P] [US3] Integration test: comment allowed on a terminal-state (ARCHIVED/DONE) Idea (Edge Cases) — `apps/api/tests/ideas/test_comments.py`.
- [X] T032 [P] [US3] Integration test: activity history for a freshly created Idea returns exactly one `created` entry — `apps/api/tests/ideas/test_activity_history.py`.
- [X] T033 [P] [US3] Integration test: activity history merges comments and transitions into one correctly-ordered timeline — `apps/api/tests/ideas/test_activity_history.py`.
- [X] T034 [P] [US3] Integration test (negative path — comment-edit-leaves-trace): deleting a comment does not remove it from the activity history, only marks it deleted (FR-011) — `apps/api/tests/ideas/test_activity_history.py`.
- [X] T035 [P] [US3] Integration test (negative path — tenant isolation): user with no Project access → 404 on comments/history read — `apps/api/tests/ideas/test_tenant_isolation.py`.

### Implementation for User Story 3

- [X] T036 [US3] Implement `apps/api/src/agenith/ideas/application/add_comment.py`, `edit_comment.py`, `delete_comment.py` — validates `idea:comment` capability (author-only for edit/delete), no terminal-state restriction (depends on T008, T009).
- [X] T037 [US3] Implement `apps/api/src/agenith/ideas/application/get_activity_history.py` — merges `IdeaTransition` + `IdeaComment` rows sorted by `created_at`, synthesizes the Idea's own creation as the first entry (depends on T009).
- [X] T038 [US3] Add `POST /ideas/{id}/comments`, `PATCH /ideas/{id}/comments/{comment_id}`, `DELETE /ideas/{id}/comments/{comment_id}`, `GET /ideas/{id}/activity` routes per contracts/ideas-api.md, wired to T036/T037 (depends on T036, T037).

**Checkpoint**: User Stories 1, 2 AND 3 independently functional — collaboration layer complete.

---

## Phase 6: User Story 4 - Idea data model supports later AI validation without redesign (Priority: P3)

**Goal**: The inert `IdeaValidationArtifact` extensibility point (FR-015).

**Independent Test**: Confirm the data model has an attachment point for future AI-validation
results without new foreign keys on the core Idea table.

### Tests for User Story 4 ⚠️

- [X] T039 [P] [US4] Schema test: `IdeaValidationArtifact` table exists with an `idea_id` FK, no other columns beyond `id`/`created_at`, and zero rows are ever written by this feature's own code paths (structural review test, not a runtime user journey) — `apps/api/tests/ideas/test_validation_artifact_schema.py`.

### Implementation for User Story 4

*(No new implementation — `IdeaValidationArtifact`'s table already exists from T003/T004; this
story only validates the structural claim.)*

**Checkpoint**: All 4 user stories independently functional — full Ideas feature complete and
tested.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories.

- [X] T040 Run `ruff check` and `mypy` across the `ideas` module, fix findings.
- [X] T041 Run quickstart.md validation end-to-end against `make dev-up` (all 5 scenario groups).
      Re-run as `scripts/validate/check_006_ideas.py`; 22/22 checks pass against a live stack
      (create/edit, full lifecycle including the skip-state 409 and terminal-state 409, comments
      + chronological activity timeline with soft-deleted comments retained, tenant-isolation
      404). No defects found — this feature's implementation matches its spec exactly.
- [X] T042 [P] Integration test: an Idea's author having their Project membership revoked (004's revoke) does not alter the Idea's retained history/authorship attribution (FR-018) — `apps/api/tests/ideas/test_revoked_author_retention.py`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories (tables, state machine,
  capability extension every story's routes call).
- **User Stories (Phase 3–6)**: All depend on Foundational completion.
  - US1 (Phase 3) has no dependency on other stories.
  - US2 (Phase 4) depends on an Idea existing (US1) to transition, but its own logic (state
    machine, T027) is independently testable against Foundational fixtures without US1's routes.
  - US3 (Phase 5) depends on an Idea existing (US1) for comments/history to attach to.
  - US4 (Phase 6) has no functional dependency — it's a structural-only story, can be validated any
    time after Foundational.
- **Polish (Phase 7)**: Depends on all 4 user stories being complete.

### Within Each User Story

- Tests MUST be written and FAIL before implementation.
- Domain/repository (Foundational) before application services.
- Application services before routes.
- Story complete before moving to next priority.

### Parallel opportunities

- Foundational domain tasks (T005–T007) run in parallel.
- All [P]-marked test tasks within a user story phase run in parallel.
- US1 and US4 can be staffed in parallel once Foundational is done (US4 has no functional
  dependency on US1).

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories).
3. Complete Phase 3: User Story 1 (Idea creation/editing).
4. Complete Phase 4: User Story 2 (lifecycle transitions) — together these deliver the
   human-owned Idea lifecycle, this feature's core value (Constitution II/III).
5. **STOP and VALIDATE**: quickstart.md scenarios 1–2 pass independently.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → test independently (Ideas creatable/editable).
3. US2 → test independently (lifecycle enforced, human-owned) — MVP reached.
4. US3 → test independently (comments/history).
5. US4 → test independently (AI-validation extensibility point) — full feature complete.
