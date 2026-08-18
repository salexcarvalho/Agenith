# Tasks: Brainstorm Web

**Input**: Design documents from `/specs/009-brainstorm-web/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/brainstorm-api.md](contracts/brainstorm-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 8 scenarios (canvas tenant isolation,
cross-Project Idea-link rejection, cross-Project edge rejection, layout persistence round-trip,
per-card concurrency resolution, card-removal-no-cascade, filter correctness, keyboard-operable
core actions). Not optional.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P2/P2/P1).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

One new backend module: `apps/api/src/agenith/brainstorm/{api,application,domain,infrastructure}/`.
Tests in `apps/api/tests/brainstorm/`. One new frontend feature directory:
`apps/web/src/features/brainstorm/`, tests colocated per 005's Vitest pattern. Authorization
extends 004's capability matrix.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New module skeletons.

- [X] T001 [P] Create module skeleton `apps/api/src/agenith/brainstorm/{api,application,domain,infrastructure}/__init__.py`.
- [X] T002 [P] Create test directory `apps/api/tests/brainstorm/__init__.py`.
- [X] T003 [P] Create frontend feature directory `apps/web/src/features/brainstorm/` with `i18n/messages.ts` scaffold (pt-BR/en-US keys empty, per 005's catalog pattern).

**Checkpoint**: Module trees exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, domain entities, and extended capability matrix every user story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [X] T004 Define SQLAlchemy ORM models for `BrainstormCanvas`, `BrainstormCard`, `BrainstormEdge` in `apps/api/src/agenith/brainstorm/infrastructure/models.py` per data-model.md, including the unique `project_id` constraint on canvas and the `ai_validation_ref` nullable hook column.
- [X] T005 Generate the Alembic migration `apps/api/migrations/versions/<rev>_brainstorm_tables.py` creating all 3 tables from T004 (depends on T004).
- [X] T006 [P] Implement `apps/api/src/agenith/brainstorm/domain/entities.py` (BrainstormCanvas, BrainstormCard, BrainstormEdge dataclasses) and `apps/api/src/agenith/brainstorm/domain/errors.py` (`CrossProjectIdeaLink`, `CrossProjectEdge`, `SelfEdge`), framework-free (Constitution VII).
- [X] T007 Extend `apps/api/src/agenith/memberships/domain/capability_matrix.py` (004, following 006/007/008's precedent) with brainstorm capabilities (`brainstorm:view`, `brainstorm:card:create`, `brainstorm:card:edit`, `brainstorm:card:delete`, `brainstorm:edge:manage`) mapped onto existing Project roles — additive only.
- [X] T008 Implement `apps/api/src/agenith/brainstorm/infrastructure/repository.py` — canvas get-or-create, Card/Edge CRUD, `list_cards(canvas_id, idea_state_filter=None)` (depends on T004).

### Foundational tests

- [X] T009 [P] Unit tests for capability matrix extension in `apps/api/tests/brainstorm/test_capabilities.py`.
- [X] T010 Migration test in `apps/api/tests/test_migrations.py` (extends 002-008's pattern) asserting all 3 Brainstorm tables exist with correct constraints (unique `project_id` on canvas, FK integrity), downgrade cleanly reverses (depends on T005).

**Checkpoint**: Foundation ready — entities, capability extension, and repository testable in
isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Project member creates and positions idea cards on a canvas (Priority: P1) 🎯 MVP

**Goal**: Canvas retrieval (auto-create), card create (new or existing Idea)/move/remove
(FR-001–FR-005, FR-012).

**Independent Test**: Pan/zoom an empty canvas, create a card, move it, confirm position persists.

### Tests for User Story 1 ⚠️

- [X] T011 [P] [US1] Integration test: GET canvas on first access → 200, auto-created empty canvas — `apps/api/tests/brainstorm/test_get_canvas.py`.
- [X] T012 [P] [US1] Integration test: create card referencing new Idea → 201, Idea created via 006's mechanism — `apps/api/tests/brainstorm/test_create_card.py`.
- [X] T013 [P] [US1] Integration test: create card referencing existing same-Project Idea → 201, no duplicate Idea — `apps/api/tests/brainstorm/test_create_card.py`.
- [X] T014 [P] [US1] Integration test (negative path): create card referencing a different-Project Idea → 400 `cross_project_idea_link` (FR-003, SC-002) — `apps/api/tests/brainstorm/test_cross_project_isolation.py`.
- [X] T015 [P] [US1] Integration test: PATCH card position → 200, persisted — `apps/api/tests/brainstorm/test_move_card.py`.
- [X] T016 [P] [US1] Integration test: DELETE card → 204, underlying Idea unaffected (FR-005) — `apps/api/tests/brainstorm/test_remove_card.py`.
- [X] T017 [P] [US1] Integration test (negative path — tenant isolation): non-member GET canvas → 404 — `apps/api/tests/brainstorm/test_tenant_isolation.py`.

### Implementation for User Story 1

- [X] T018 [US1] Implement `apps/api/src/agenith/brainstorm/application/get_or_create_canvas.py` (depends on T008).
- [X] T019 [US1] Implement `apps/api/src/agenith/brainstorm/application/create_card.py` — validates same-Project Idea reference (new-Idea mode delegates to 006's create-Idea use case; existing-Idea mode validates FR-003) (depends on T006, T008).
- [X] T020 [US1] Implement `apps/api/src/agenith/brainstorm/application/move_card.py` (depends on T008).
- [X] T021 [US1] Implement `apps/api/src/agenith/brainstorm/application/remove_card.py` — cascades edge removal, never touches the Idea (depends on T008).
- [X] T022 [US1] Implement API routes (GET canvas, POST/PATCH/DELETE card) in `apps/api/src/agenith/brainstorm/api/routes.py`, wired to `get_current_session` + capability checks (depends on T018-T021, T007).
- [X] T023 [P] [US1] Implement `apps/web/src/features/brainstorm/Canvas.tsx` — pan/zoom viewport container (CSS transforms, research.md Decision 1).
- [X] T024 [P] [US1] Implement `apps/web/src/features/brainstorm/Card.tsx` — positioned card component with drag handling and a non-drag keyboard-operable "add card" flow (FR-018).
- [X] T025 [US1] Implement `apps/web/src/features/brainstorm/useCanvasLayout.ts` — fetch/create/move/remove card hook consuming T022's endpoints (depends on T023, T024).
- [X] T026 [P] [US1] Frontend test: card creation and drag-to-move round-trip in `apps/web/src/features/brainstorm/__tests__/Canvas.test.tsx` (Vitest + RTL, per 005's pattern).

**Checkpoint**: Canvas + card CRUD independently functional and testable.

---

## Phase 4: User Story 4 - Canvas layout persists per Project (Priority: P1)

**Goal**: Cross-session/cross-member layout consistency, per-card concurrency resolution
(FR-008–FR-009).

**Independent Test**: One member arranges cards, another member (or new session) sees identical
layout.

### Tests for User Story 4 ⚠️

- [X] T027 [P] [US4] Integration test: layout arranged by member A is read back identically by member B (SC-001) — `apps/api/tests/brainstorm/test_layout_persistence.py`.
- [X] T028 [P] [US4] Integration test: concurrent updates to the *same* card resolve deterministically (last-write-wins by timestamp), including identical-timestamp tie-break (FR-009, Edge Cases) — `apps/api/tests/brainstorm/test_concurrency.py`.
- [X] T029 [P] [US4] Integration test: concurrent updates to *different* cards both apply independently, neither lost (FR-009) — `apps/api/tests/brainstorm/test_concurrency.py`.

### Implementation for User Story 4

- [X] T030 [US4] Verify/adjust T020's `move_card.py` write path to use a single atomic UPDATE keyed by `card_id` with server-assigned `updated_at`, ensuring DB-native write ordering resolves same-timestamp ties (depends on T020, T028).

**Checkpoint**: Layout persistence and concurrency behavior verified independently of Phase 3's
happy-path tests.

---

## Phase 5: User Story 2 - Project member relates cards with edges (Priority: P2)

**Goal**: Edge create/remove with same-canvas constraint (FR-006–FR-007).

**Independent Test**: Create two cards, draw an edge, confirm visible/persisted, remove it.

### Tests for User Story 2 ⚠️

- [X] T031 [P] [US2] Integration test: create edge between two same-canvas cards → 201 — `apps/api/tests/brainstorm/test_create_edge.py`.
- [X] T032 [P] [US2] Integration test (negative path): create edge with a card from a different Project's canvas → 400 `cross_project_edge` (FR-007, SC-002) — `apps/api/tests/brainstorm/test_cross_project_isolation.py`.
- [X] T033 [P] [US2] Integration test (negative path): create self-edge (`from_card_id == to_card_id`) → 400 — `apps/api/tests/brainstorm/test_create_edge.py`.
- [X] T034 [P] [US2] Integration test: remove edge → 204, no longer in canvas GET — `apps/api/tests/brainstorm/test_remove_edge.py`.

### Implementation for User Story 2

- [X] T035 [US2] Implement `apps/api/src/agenith/brainstorm/application/create_edge.py` — validates both cards belong to the same canvas and are distinct (depends on T006, T008).
- [X] T036 [US2] Implement `apps/api/src/agenith/brainstorm/application/remove_edge.py` (depends on T008).
- [X] T037 [US2] Implement API routes (POST/DELETE edge) in `apps/api/src/agenith/brainstorm/api/routes.py` (depends on T035, T036, T022).
- [X] T038 [P] [US2] Implement `apps/web/src/features/brainstorm/EdgeLayer.tsx` — SVG overlay rendering edges from card positions (depends on T023).
- [X] T039 [US2] Wire edge create/remove interactions into `Canvas.tsx`/`useCanvasLayout.ts` (depends on T038, T025, T037).

**Checkpoint**: Edges independently functional and testable, layered on Phase 3's card foundation.

---

## Phase 6: User Story 3 - Project member navigates and filters the canvas (Priority: P2)

**Goal**: Idea-state filter, navigation to Idea detail (FR-010–FR-011, FR-013).

**Independent Test**: Create cards with varying Idea states, filter, confirm hidden-not-deleted,
clear filter, navigate to Idea detail.

### Tests for User Story 3 ⚠️

- [X] T040 [P] [US3] Integration test: filter by `idea_state` → only matching cards returned, others' data unaffected (FR-010) — `apps/api/tests/brainstorm/test_filters.py`.
- [X] T041 [P] [US3] Frontend test: applying/clearing a filter shows/hides cards without data loss in `apps/web/src/features/brainstorm/__tests__/CanvasFilters.test.tsx`.
- [X] T042 [P] [US3] Frontend test: "open idea" navigates to 006's existing Idea detail route, comments/history shown are 006's `IdeaComment`/`IdeaTransition` data (research.md Decision 2, FR-013) — `apps/web/src/features/brainstorm/__tests__/CardNavigation.test.tsx`.

### Implementation for User Story 3

- [X] T043 [US3] Implement `apps/api/src/agenith/brainstorm/application/list_cards_filtered.py` and wire `idea_state` query param on the canvas GET route (depends on T008, T022).
- [X] T044 [P] [US3] Implement `apps/web/src/features/brainstorm/CanvasFilters.tsx` — basic filter controls, keyboard-operable (FR-018) (depends on T023).
- [X] T045 [US3] Implement "open idea" navigation from `Card.tsx` to 006's Idea detail route (depends on T024).

**Checkpoint**: Filters and navigation independently functional and testable.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T046 [P] Add pt-BR/en-US translation keys for all brainstorm UI strings in `apps/web/src/features/brainstorm/i18n/messages.ts` (Constitution XIII, FR-017) — no hardcoded strings remain.
- [X] T047 [P] Accessibility pass: confirm all core actions (add card, open card, filter, navigate) have keyboard-operable paths per FR-018/SC-004, documented in quickstart.md Scenario coverage.
- [X] T048 Full quickstart.md validation run (all 5 scenarios) against a local environment.
      Re-run as `scripts/validate/check_009_brainstorm.py`; 20/20 checks pass (canvas
      auto-creation, cross-project idea/edge link rejection, position updates, edge
      creation/deletion, cross-member layout consistency via a real 004 invitation flow,
      idea_state filtering, tenant-isolation 404). No defects found.
- [X] T049 [P] API documentation review: confirm `contracts/brainstorm-api.md` matches final route implementations exactly (paths, status codes, error bodies).

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US4, builds on Phase 3's card write
  path) → Phase 5 (US2, builds on Phase 3's cards) → Phase 6 (US3, builds on Phase 3's cards) →
  Phase 7 (Polish).
- US1 and US4 are both P1 but sequenced because US4's concurrency tests (T027-T029) exercise the
  same `move_card.py` write path US1 builds (T020) — not a hard blocking dependency at the
  requirements level, but a practical implementation-order efficiency.
- US2 and US3 (both P2) have no dependency on each other and MAY be implemented in either order or
  in parallel once Phase 3 is complete.

## Parallel Execution Examples

- Within Phase 2: T006, T007 in parallel (different files) after T004/T005 land.
- Within Phase 3: T011-T017 (all test files) in parallel; T023, T024 (different frontend files) in
  parallel.
- Within Phase 5: T031-T034 (all test files) in parallel.

## Suggested MVP Scope

User Story 1 (Phase 3) alone: canvas + card CRUD with cross-Project rejection. Delivers the
spatial-canvas core value; edges/filters/concurrency-hardening (Phases 4-6) layer on top.
