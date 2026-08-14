# Data Model: Boards & Tasks

## Board

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `project_id` | UUID, FK → Project, not null | Immutable after creation |
| `name` | varchar, not null | |
| `created_by` | UUID, FK → User, not null | |
| `created_at` | timestamptz, not null | |
| `updated_at` | timestamptz, not null | |

## Column

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `board_id` | UUID, FK → Board, not null | |
| `name` | varchar, not null | Default template: Backlog, To Do, In Progress, Review, Done (FR-001) |
| `position` | rank (varchar/numeric, research.md Decision 1) | not null |
| `wip_limit` | integer, nullable | `NULL` = no limit (FR-003) |

**Deletion rule**: rejected (409, per research.md/003's archive-block precedent) while ≥1 Task
references this Column (FR-004).

## Task

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `board_id` | UUID, FK → Board, not null | Immutable after creation (Edge Cases — no cross-Board moves) |
| `column_id` | UUID, FK → Column, not null | Mutable (this is what "moving" a Task changes) |
| `project_id` | UUID, FK → Project, not null | Denormalized from Board for query/authorization convenience; immutable |
| `title` | varchar, not null | FR-005 |
| `description` | text, nullable | Rich description (FR-006) |
| `priority` | enum or varchar, nullable | Plan-level exact value set (e.g., LOW/MEDIUM/HIGH/URGENT) — not a product decision, PRD doesn't enumerate specific values |
| `due_date` | date, nullable | |
| `labels` | text[] or jsonb array, nullable | Free-text, no controlled vocabulary (mirrors 006's tags) |
| `task_type` | varchar, not null, default `"task"` | FR-016 extensibility field — single value in this feature, extensible later to Epic/Story/Feature/Bug/Subtask without schema redesign |
| `idea_id` | UUID, FK → Idea (006), nullable | FR-014; application-layer validated same-`project_id` (research.md Decision 2) |
| `position` | rank (varchar/numeric) | not null — ordering within `column_id` |
| `reporter_id` | UUID, FK → User, not null | FR-005, Constitution XII |
| `created_at` | timestamptz, not null | |
| `updated_at` | timestamptz, not null | |

## TaskAssignee (join table — flat, equal assignees per Clarifications)

| Field | Type | Notes |
|---|---|---|
| `task_id` | UUID, FK → Task, not null | |
| `user_id` | UUID, FK → User, not null | |
| `assigned_at` | timestamptz, not null | |

**Uniqueness**: `(task_id, user_id)` unique. No `is_primary` column (Clarifications — flat, equal).

## TaskChecklistItem

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `task_id` | UUID, FK → Task, not null | |
| `text` | varchar, not null | |
| `completed` | boolean, not null, default `false` | |
| `position` | rank (varchar/numeric) | Same ordering approach as Task/Column (research.md Decision 1) |
| `created_at` | timestamptz, not null | |

## TaskComment

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `task_id` | UUID, FK → Task, not null | |
| `author_user_id` | UUID, FK → User, not null | |
| `body` | text, not null | |
| `created_at` | timestamptz, not null | |
| `edited_at` | timestamptz, nullable | |
| `deleted_at` | timestamptz, nullable | Soft-delete, same shape as 006's `IdeaComment` |

**Flat structure**: no `parent_comment_id`, mirrors 006's Clarifications decision (FR-011).

## TaskDependency

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `project_id` | UUID, FK → Project, not null | Denormalized for scoping cycle-detection queries to one Project |
| `blocking_task_id` | UUID, FK → Task, not null | The Task that must complete first |
| `blocked_task_id` | UUID, FK → Task, not null | The Task waiting on it |
| `created_by` | UUID, FK → User, not null | |
| `created_at` | timestamptz, not null | |

**Uniqueness**: `(blocking_task_id, blocked_task_id)` unique — no duplicate identical edges.

**Cycle rule**: rejected at creation if adding this edge would create a cycle reachable from
`blocked_task_id` back to `blocking_task_id` in the same Project's existing edge set (FR-012,
research.md Decision 3).

## TaskAttachmentRef / TaskGithubRef / TaskSpecRef (structural extensibility, FR-015)

Each: `id` (UUID PK), `task_id` (FK → Task, not null), `created_at`. No other columns — populated by
nothing in this feature (research.md Decision 4). Each later feature (008/015/016 respectively)
extends its own table additively.

## Activity History (derived view, mirrors 006's pattern)

`GET /tasks/{id}/activity` merges Task moves (a move-log entry created by `move_task.py`, not a
persisted `TaskMove` table unless movement volume later warrants one — for this feature, move
events are recorded inline in the activity log alongside checklist/comment/dependency events),
checklist changes, comments, and dependency declarations, sorted by `created_at` (FR-013).

## Validation rules (from Functional Requirements)

- `Board.name`, `Column.name`, `Task.title`: non-empty, reasonable max length.
- `Task.column_id` MUST reference a `Column` belonging to the same `board_id` as the Task (never
  cross-Board).
- `Task.idea_id`, when set, MUST reference an `Idea` with the same `project_id` as the Task
  (FR-014, application-layer check per research.md Decision 2).
- Column deletion MUST be rejected while ≥1 Task references it (FR-004).
- Task move into a `wip_limit`-at-capacity Column MUST be rejected (FR-008, Clarifications Q1).
- `TaskDependency` creation MUST be rejected if it would create a cycle (FR-012).
- Existence-check responses for any Board/Task/comment/checklist item the requester lacks Project
  access to MUST be 404, never a distinguishable 403 (FR-019, matching 002/003/004/006).
