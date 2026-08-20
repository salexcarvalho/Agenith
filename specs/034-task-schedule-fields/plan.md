# Implementation Plan: Task Schedule Fields

**Branch**: `034-task-schedule-fields` (stacked on 033) | **Date**: 2026-08-20 | **Spec**: [spec.md](spec.md)

## Summary
Purely additive schedule columns on tasks + validation in the existing update path + task
detail UI. Feeds 035 (Gantt). No new routes; no behavior change to Kanban.

## Technical Context
Migration 0026 (down_revision 0025, stacked). tasks: +start_date date NULL, +estimate_days
numeric(6,2) NULL, +milestone bool NOT NULL default false, +progress smallint NOT NULL
default 0 CHECK 0..100. Update via existing PATCH /tasks/{id} (update_task service).
invalid_schedule 400 when start_date > due_date. Web: schedule block in TaskDetail.

## Constitution Check
II/III PASS (no automation touches the fields — FR-005). X PASS (additive migration).
XIII PASS (i18n). XVI PASS (gates). No violations.

## Project Structure
```
apps/api/migrations/versions/0026_task_schedule_fields.py
apps/api/src/agenith/tasks/{domain/entities.py,infrastructure/models.py,infrastructure/repository.py}
apps/api/src/agenith/tasks/application/update_task.py   # validation
apps/api/src/agenith/tasks/api/router.py                # request/response fields
apps/api/tests/tasks/test_schedule_fields.py
apps/web/src/features/tasks/TaskDetail.tsx              # schedule block
apps/web/tests/tasks/TaskSchedule.test.tsx
scripts/validate/check_034_schedule.py
```

## Complexity Tracking
*(empty)*
