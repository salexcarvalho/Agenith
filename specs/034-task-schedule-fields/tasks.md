# Tasks: Task Schedule Fields

## Phase 1: Setup
- [X] T001 Confirm stack base (033) and dev migration head 0025

## Phase 2: Foundational
- [X] T002 Migration 0026_task_schedule_fields.py (4 additive columns, progress CHECK) in apps/api/migrations/versions/
- [X] T003 Entity/model/repository additions in apps/api/src/agenith/tasks/

## Phase 3: US1+US2 (P1/P2)
- [X] T004 [US1] update_task validation (invalid_schedule; estimate > 0) + router request/response fields in apps/api/src/agenith/tasks/
- [X] T005 [P] [US1] Tests: patch/read all fields, start>due both directions, clears, defaults in apps/api/tests/tasks/test_schedule_fields.py
- [X] T006 [US2] progress 0-100 (pydantic) + test in the same file
- [X] T007 [US1] Web: schedule block on TaskDetail (dates, estimate, milestone, progress) + i18n in apps/web/src/features/tasks/TaskDetail.tsx
- [X] T008 [P] [US1] Web tests in apps/web/tests/tasks/TaskSchedule.test.tsx

## Phase 4: Polish
- [X] T009 [P] check_034_schedule.py registered in scripts/validate/run.py
- [X] T010 Full gates + quickstart
