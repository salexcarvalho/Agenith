# Implementation Plan: Gantt View

**Branch**: `035-gantt-view` (stacked on 034) | **Date**: 2026-08-20 | **Spec**: [spec.md](spec.md)

## Summary
Read-only Gantt per board: one new bulk-read route (board dependency edges), a web view that
lays tasks out on a CSS-grid day scale (bars from 034's fields, milestone diamonds, progress
fill, no external chart lib), and an unscheduled section. Row click → task detail.

## Technical Context
API: GET /boards/{board_id}/dependencies → {edges: [{blocking_task_id, blocked_task_id}]},
board-read authorization (same guard as board tasks read). Web: GanttView under
features/boards, route /boards/:boardId/gantt, link from BoardDetail. Day scale from
min(start)/max(due) ±1d; bar geometry = grid-column start/span; progress = inner fill width;
milestone = ◆ when milestone true (single-day). Deps indicator per row from the edges map.

## Constitution Check
II/III PASS (read-only). XIII PASS (i18n). XVI PASS (gates). No schema change. No violations.

## Project Structure
```
apps/api/src/agenith/tasks/api/router.py            # +GET /boards/{id}/dependencies
apps/api/tests/tasks/test_board_dependencies.py
apps/web/src/features/boards/GanttView.tsx
apps/web/src/features/boards/gantt.ts               # pure date/geometry helpers
apps/web/src/features/boards/api/boardsClient.ts    # fetchBoardDependencies
apps/web/tests/boards/GanttView.test.tsx
scripts/validate/check_035_gantt.py
```

## Complexity Tracking
*(empty)*
