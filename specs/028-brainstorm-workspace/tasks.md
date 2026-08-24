# Implementation Tasks: Brainstorm Workspace

**Branch**: `028-brainstorm-workspace` | **Date**: 2026-08-16 | **Spec**: [spec.md](./spec.md), [plan.md](./plan.md), [data-model.md](./data-model.md), [contracts/new-endpoints.md](./contracts/new-endpoints.md)

## Backend

- [x] T001 Add BrainstormLane domain entity
  - **File**: `apps/api/src/agenith/brainstorm/domain/entities.py`
  - Add `BrainstormLane` dataclass with fields: `id`, `canvas_id`, `name`, `position`, `created_by`, `created_at`, `updated_at`

- [x] T002 Add LaneHasCards domain error
  - **File**: `apps/api/src/agenith/brainstorm/domain/errors.py`
  - Add `LaneHasCards` error class extending `BrainstormDomainError`

- [x] T003 Update BrainstormCardModel with lane_id FK
  - **File**: `apps/api/src/agenith/brainstorm/infrastructure/models.py`
  - Add `lane_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("brainstorm_lanes.id", ondelete="RESTRICT"), nullable=True)` to `BrainstormCardModel`
  - Add index on `lane_id`

- [x] T004 Add BrainstormLaneModel
  - **File**: `apps/api/src/agenith/brainstorm/infrastructure/models.py`
  - Add `BrainstormLaneModel` with fields: `id`, `canvas_id`, `name`, `position`, `created_by`, `created_at`, `updated_at`

- [x] T005 Add repository methods for lanes
  - **File**: `apps/api/src/agenith/brainstorm/infrastructure/repository.py`
  - Add methods: `create_lane`, `get_lane_by_id`, `list_lanes_for_canvas`, `update_lane_fields`, `count_cards_in_lane`, `delete_lane`

- [x] T006 Create application service - create_lane
  - **File**: `apps/api/src/agenith/brainstorm/application/create_lane.py`
  - Service that creates a new lane for a canvas, computes fractional rank position

- [x] T007 Create application service - rename_lane
  - **File**: `apps/api/src/agenith/brainstorm/application/rename_lane.py`
  - Service that renames a lane and/or updates its position (accepts `name` and/or `position`)

- [x] T008 Reorder lanes via rename_lane (no separate service)
  - Reordering a lane is performed through `PATCH /projects/{project_id}/brainstorm/lanes/{lane_id}`
    with a `position` field (see contracts/new-endpoints.md); `rename_lane` applies the new
    fractional rank. No `reorder_lanes.py` service or dedicated reorder route exists — the
    client computes the new rank with `rank_between` between neighboring lanes, the same way
    the Board Column reorder UI already does (feature 007).

- [x] T009 Create application service - delete_lane
  - **File**: `apps/api/src/agenith/brainstorm/application/delete_lane.py`
  - Service that blocks deletion if lane has cards, mirrors `delete_column` pattern from 007

- [x] T010 Create application service - assign_card_lane
  - **File**: `apps/api/src/agenith/brainstorm/application/assign_card_lane.py`
  - Service that sets/clears `BrainstormCard.lane_id`

- [x] T011 Add 5 API routes in router.py
  - **File**: `apps/api/src/agenith/brainstorm/api/router.py`
  - Add routes:
    - `POST /projects/{project_id}/brainstorm/lanes`
    - `PATCH /projects/{project_id}/brainstorm/lanes/{lane_id}`
    - `DELETE /projects/{project_id}/brainstorm/lanes/{lane_id}`
    - `PATCH /projects/{project_id}/brainstorm/cards/{card_id}/lane`
    - Update `GET /projects/{project_id}/brainstorm/canvas` to include `lanes` array

- [x] T012 Create Alembic migration 0021_brainstorm_lanes.py
  - New table `brainstorm_lanes` and nullable `lane_id` column on `brainstorm_cards`

## Frontend

- [x] T013 Update brainstormClient.ts
  - Add lane API methods: `createLane`, `renameLane(projectId, laneId, name, position)`, `deleteLane`, `assignCardLane`
  - Add `lanes` to `CanvasDto` (no separate `reorderLanes` function — reorder is a `renameLane` call with a new `position`)

- [x] T014 Update Canvas.tsx
  - Render lanes as containers with cards grouped underneath
  - Show "Unassigned" default group for cards with `lane_id = null`

- [x] T015 Update Card.tsx
  - Add lane assignment control (existing drag stays position-only within a lane's area)

- [x] T016 Create Lane.tsx
  - New component: one lane container + rename/delete/reorder controls

- [x] T017 Update brainstorm.css
  - Add lane layout rules extending prior redesign's canvas styling

- [x] T018 Add i18n messages
  - **File**: `apps/web/src/i18n/messages.txt` (or relevant i18n file)
  - Add lane-related strings with `en-US` and `pt-BR` translations

## Testing

- [x] T019 Run pytest backend tests
  - Execute `AGENITH_TEST_DATABASE_URL="postgresql+psycopg://test:test@localhost:55432/test" .venv/bin/python -m pytest tests/brainstorm/ -v`

- [x] T020 Run frontend tests
  - Execute `cd apps/web && npx vitest run` and `npx tsc --noEmit`

- [ ] T021 Manual validation scenarios
  - Follow `quickstart.md` scenarios 1-12 to verify all acceptance criteria
  - 2026-08-23: os caminhos de API dos 12 cenários rodam automatizados em
    `scripts/validate/check_028_brainstorm_lanes.py` (21 checks passando contra a stack viva).
    Resta a verificação visual do arrasto/agrupamento de lanes no navegador.
