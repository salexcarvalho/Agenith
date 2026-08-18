# Research: Brainstorm Workspace

No `NEEDS CLARIFICATION` markers remained in the Technical Context — this feature
extends an existing module with an established pattern in three other places
(Board Columns, Idea tags, Brainstorm cards/edges themselves). Research below
documents why each of those existing patterns was reused rather than inventing a
new one.

## Decision 1: Lanes are a single flexible concept, not separate "status columns"
and "clusters" entities

- **Decision**: One `BrainstormLane` entity serves both use cases the request named
  (status-like columns and thematic clusters) — distinguished only by what a member
  names it.
- **Rationale**: The two use cases differ only in naming convention, not in behavior
  (both are named, orderable, board-scoped groups a card belongs to or not). Two
  parallel entities would double the CRUD surface, the UI, and the tests for zero
  behavioral difference.
- **Alternatives considered**: Separate `Status` (fixed vocabulary) and `Cluster`
  (free-form) entities — rejected: a fixed-vocabulary status entity would either
  duplicate the Idea's own governed `idea_state` (confusing which "status" is
  authoritative) or invent a second, competing status concept with no lifecycle
  rules of its own. A single free-form Lane sidesteps both problems.

## Decision 2: Lane assignment never touches the Idea lifecycle state machine

- **Decision**: `BrainstormCard.lane_id` is fully independent of `Idea.state`;
  moving a card between lanes never calls `transition_idea` or its state machine.
- **Rationale**: `Idea.state` (006) is a governed lifecycle with a fixed transition
  graph (`DRAFT → PROPOSED → IN_REVIEW → {APPROVED|REJECTED} → ...`), its own
  `idea:transition` capability, optimistic-lock concurrency handling, and (via 013)
  approval-engine integration. Overloading free-form drag-and-drop lane assignment
  onto that state machine would either (a) silently attempt invalid transitions most
  of the time, since the graph is not a simple linear sequence lanes could map onto,
  or (b) require gating lane moves behind the stricter `idea:transition` capability,
  defeating the point of a lightweight, low-friction organizational tool.
- **Alternatives considered**: Making each Lane correspond 1:1 to an `IdeaState` and
  driving drag-and-drop through `transition_idea` — rejected for the reason above;
  also would have made Lanes a fixed, non-renameable set of exactly 9 items,
  contradicting the "member manages lanes freely" requirement (US2).

## Decision 3: Lane deletion is blocked while non-empty, mirroring Board Column deletion (007)

- **Decision**: `DELETE` on a Lane with `count_cards_in_lane > 0` fails with a
  `LaneHasCards` error; the member must move cards out first.
- **Rationale**: `agenith.boards.application.manage_columns.delete_column` already
  established this exact rule for a directly analogous entity (`ColumnHasTasks`
  blocks deleting a Board Column that still holds Tasks). Reusing an established,
  already-tested pattern is lower-risk than inventing a second data-loss policy
  (e.g., auto-unassigning cards) for what is conceptually the same kind of entity.
- **Alternatives considered**: Auto-move cards to "unassigned" on lane delete —
  rejected as an inconsistent precedent within the same codebase for the same class
  of problem, and a silent data-movement side effect the member did not ask for.

## Decision 4: Lane ordering reuses the existing fractional-rank helper

- **Decision**: `BrainstormLane.position` is a `str` fractional rank, computed via
  the existing `agenith.tasks.domain.ordering.rank_between` — the same helper
  `boards.application.manage_columns` already uses for Column ordering.
- **Rationale**: Avoids a second, parallel ordering implementation; fractional-rank
  strings let a lane be inserted between two others without renumbering every row,
  a property this codebase already relies on for Columns.
- **Alternatives considered**: Integer position with renumbering on every reorder —
  rejected as strictly more write traffic and lock contention for no behavioral gain
  over the already-adopted fractional-rank approach.

## Decision 5: Capability mapping reuses two existing Brainstorm capabilities, introduces none

- **Decision**: Lane CRUD and reorder (`create/rename/reorder/delete`) require
  `Capability.BRAINSTORM_EDGE_MANAGE`; card-to-lane assignment requires
  `Capability.BRAINSTORM_CARD_EDIT`.
- **Rationale**: Edges are the existing canvas-structure-level entity (exist
  independently of any single card, connect the board's overall shape) —  Lanes are
  the same class of thing, so they reuse the same "manages canvas structure" tier.
  Assigning a card to a lane is behaviorally identical to `move_card` (both mutate
  where a card sits on the board), so it reuses the same tier that already gates
  `PATCH .../cards/{id}`.
- **Alternatives considered**: A single capability for everything lane-related —
  rejected because it would let a caller who can only edit card content (but not
  manage board structure) also reshape the board's lane layout, a broader grant than
  today's `BRAINSTORM_CARD_EDIT` implies for the equivalent card-move action.
