# Tasks: Gantt View

## Phase 1: Setup
- [X] T001 Confirm stack base (034)

## Phase 2: US2 backend (bulk edges)
- [X] T002 [US2] GET /boards/{board_id}/dependencies (board-scoped edges, board-read auth) in apps/api/src/agenith/tasks/api/router.py
- [X] T003 [P] [US2] Tests: edges exact set, cross-board excluded, RBAC in apps/api/tests/tasks/test_board_dependencies.py

## Phase 3: US1+US2 web
- [X] T004 [US1] gantt.ts pure helpers: range, day index, bar geometry, milestone rule in apps/web/src/features/boards/gantt.ts
- [X] T005 [P] [US1] Unit tests for helpers in apps/web/tests/boards/gantt.test.ts
- [X] T006 [US1] GanttView + route /boards/:boardId/gantt + link from BoardDetail + i18n in apps/web/src/features/boards/GanttView.tsx
- [X] T007 [US2] Dependency indicators per row (blocked by / blocks, titles) in GanttView
- [X] T008 [P] [US1] Component tests (bar, milestone, unscheduled, empty, dep indicator) in apps/web/tests/boards/GanttView.test.tsx

## Phase 4: Polish
- [X] T009 [P] check_035_gantt.py registered in scripts/validate/run.py
- [X] T010 Full gates + quickstart
