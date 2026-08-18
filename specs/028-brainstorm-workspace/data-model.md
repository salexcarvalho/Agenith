# Data Model: Brainstorm Workspace

## BrainstormLane

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| canvas_id | UUID (FK → BrainstormCanvas, 009) | Board-scoped — not shared across canvases/Projects |
| name | text | Member-provided; no fixed vocabulary (research.md Decision 1) |
| position | text (fractional rank) | Via `rank_between` (research.md Decision 4), same pattern as `boards.Column.position` (007) |
| created_by | UUID (FK → User) | |
| created_at | timestamptz | |
| updated_at | timestamptz | Bumped on rename/reorder |

## BrainstormCard (extended, 009)

| Field | Type | Notes |
|---|---|---|
| lane_id | UUID, nullable (FK → BrainstormLane) | **New.** `NULL` = unassigned (default group, FR-003) — a normal, first-class value, not an error state. `ON DELETE` behavior: irrelevant in practice, since a Lane cannot be deleted while it has cards (FR-006/research.md Decision 3) — set `RESTRICT` at the DB level as a defense-in-depth backstop matching that application-level rule. |

All other `BrainstormCard` fields (id, canvas_id, idea_id, position_x, position_y,
created_by, created_at, updated_at, ai_validation_ref) are unchanged from 009.

## State / Lifecycle

No entity in this feature has an approval-gated lifecycle. A Lane is
present/renamed/reordered/removed; a Card's `lane_id` is set/cleared. Both mirror
009's existing card/edge model: "a reversible spatial/organizational arrangement
action, not a governed lifecycle transition" — explicitly and deliberately distinct
from `Idea.state`'s own governed state machine (006), which this feature never
reads or writes (FR-008, research.md Decision 2).

Constraint: a `BrainstormLane` MUST NOT be deleted while `count_cards_in_lane(lane_id) > 0`
(FR-006) — enforced at the application layer (mirrors
`boards.application.manage_columns.delete_column`'s `ColumnHasTasks` check) with a
DB-level `RESTRICT` FK as a backstop.

## Relationships Summary

```text
BrainstormCanvas (009) 1───* BrainstormLane
BrainstormLane 1───* BrainstormCard (lane_id, nullable)
BrainstormCard *───1 Idea (006, unchanged — lane assignment never touches Idea.state)
```

## Non-goals (explicitly out of scope, see spec.md Assumptions)

- Multi-lane assignment (a card in more than one lane) — not modeled; `lane_id` is
  singular and nullable, not a join table.
- Any AI-derived lane suggestion, duplicate detection, or automatic assignment —
  reserved for the later AI brainstorm-analysis phase of the same roadmap; this
  model has no field or hook for it (deliberately, unlike 009's
  `ai_validation_ref`, which was built as a structural extensibility hook — no
  equivalent hook is added here because the later phase's design is not yet
  specified and should not be guessed at now).
