# Feature Specification: Brainstorm Workspace

**Feature Branch**: `028-brainstorm-workspace`

**Created**: 2026-08-16

**Status**: Draft

**Input**: User description: "Restructure the Brainstorm board into a real organized workspace. Today cards float freely on an x/y canvas with no grouping, categories, status lanes, or clusters — a card has no place within the context, it just looks dropped on the screen. We need clear visual/organizational structure: group by status (columns) and/or by theme (clusters), so every idea has a defined place. This is Phase 1 of a 5-phase roadmap (Phase 5, the visual/navigation redesign, is already implemented and committed); Phase 1 lays the structural/data-model foundation the later AI-analysis phase will build on. Do NOT add AI grouping/duplicate-detection/analysis in this feature — that is reserved for a later phase. This feature is purely: give the brainstorm board a real organizational structure (columns/status and/or clusters) that a user manages manually."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give every idea a place on the board (Priority: P1)

A Project member opens the Brainstorm board, creates one or more named lanes (e.g.
"Onboarding ideas", "Needs research", or simply a status-like label such as "Ready to
plan"), and assigns existing or new cards to a lane — so every card has a clear,
visible home instead of sitting at an arbitrary spot on an open canvas.

**Why this priority**: This is the exact gap reported: cards look "dropped on the
screen" with no organizational context. Nothing else in this feature has value until
a card can belong somewhere.

**Independent Test**: Create two lanes, assign a mix of new and existing cards across
them, and confirm every card renders grouped under its lane while any card left
unassigned renders in a clearly labeled default group — independently verifiable
without lane management (Story 2) or filtering (Story 3).

**Acceptance Scenarios**:

1. **Given** an authorized member viewing a Brainstorm board, **When** they create a
   lane with a name, **Then** the lane appears on the board and can receive cards.
2. **Given** a card with no lane assigned, **When** the member assigns it to a lane,
   **Then** the card renders within that lane and no longer appears in the
   unassigned group.
3. **Given** a card already in a lane, **When** the member moves it to a different
   lane, **Then** it appears only in the new lane.
4. **Given** a card in a lane, **When** the member unassigns it, **Then** it returns
   to the default unassigned group rather than disappearing.
5. **Given** a card that has never been assigned, **When** the board is viewed,
   **Then** it appears in the default unassigned group, not hidden or lost.

---

### User Story 2 - Manage lanes as the board evolves (Priority: P2)

A Project member renames a lane as its purpose becomes clearer, reorders lanes to
match the team's priorities, and removes a lane that is no longer needed.

**Why this priority**: Lower priority than Story 1 because the board is already
usable once cards can be grouped at all; lane upkeep is a quality-of-life need that
emerges after the board has been in use for a while, not a blocking gap.

**Independent Test**: Rename a lane, reorder two lanes, attempt to delete a lane that
still holds a card (blocked), then delete an empty lane (succeeds) — independently
testable of Stories 1 and 3.

**Acceptance Scenarios**:

1. **Given** an existing lane, **When** the member renames it, **Then** the new name
   is what displays everywhere the lane appears on the board.
2. **Given** two or more lanes, **When** the member reorders them, **Then** the new
   order persists and is shown consistently to every viewer of the board.
3. **Given** a lane that still contains at least one card, **When** the member
   attempts to delete it, **Then** the deletion is blocked and the member is told to
   move the cards out first.
4. **Given** an empty lane, **When** the member deletes it, **Then** it is removed
   and no longer offered as a destination for cards.

---

### User Story 3 - Narrow the board without losing the grouping (Priority: P3)

A Project member applies the board's existing idea-state filter while lanes are in
use, and still sees cards grouped by lane — just narrowed to the ones matching the
filter — rather than the filter flattening the board back into an unorganized list.

**Why this priority**: Lowest priority because the value of grouping already exists
after Story 1; this only preserves that value when the board's pre-existing filter
(feature 009) is also in play.

**Independent Test**: With multiple lanes holding cards of different states, apply
the existing state filter and confirm each lane still shows only its own matching
cards (or an empty-lane notice) — independently testable of Stories 1-2.

**Acceptance Scenarios**:

1. **Given** multiple lanes holding cards of different states, **When** the existing
   state filter is applied, **Then** each lane shows only the cards matching that
   filter, and a lane with zero matches shows as an empty group rather than
   disappearing.
2. **Given** a lane, **When** the member views the board, **Then** they can see how
   many cards that lane currently holds.

### Edge Cases

- What happens when a member tries to delete a lane that still has cards in it? →
  Blocked, with a message telling them to move the cards out first — the same
  zero-data-loss rule already enforced for Board columns that still contain Tasks
  (feature 007), applied here for consistency rather than inventing a new rule.
- What happens when two members reorder lanes at the same time? → Last-write-wins on
  the lane's position, mirroring the existing per-card last-write-wins rule already
  established for canvas card positions (feature 009).
- What happens to Brainstorm boards and cards that already exist today? → Every
  existing card starts unassigned (in the default group); no guess is made about
  which lane a pre-existing card "belongs" to.
- What happens when a member without edit rights on the canvas views the board? →
  They see lanes and card placement read-only; they cannot create, rename, reorder,
  or delete a lane, or assign a card to one — the same capability boundary that
  already governs adding, moving, or linking cards today (feature 009).
- What happens to a card's existing idea-state badge (feature 006/009) when it is
  assigned to a lane? → Nothing changes. Lane assignment is a Brainstorm-board-only
  organizational action; it never reads, writes, or otherwise interacts with the
  Idea's own governed lifecycle state, which keeps its own separate transition rules
  and approval boundaries untouched.
- What happens with many lanes on a narrow screen? → Every lane must stay
  individually reachable (e.g., by scrolling), not cut off or hidden — matching the
  existing narrow-viewport handling already established for Board columns.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let an authorized Project member create a named lane
  on that Project's Brainstorm board.
- **FR-002**: The system MUST let an authorized member assign a card to at most one
  lane, or to none.
- **FR-003**: Cards not assigned to any lane MUST always be visibly grouped together
  in a clearly labeled default group — never hidden or unaccounted for.
- **FR-004**: The system MUST let an authorized member rename an existing lane.
- **FR-005**: The system MUST let an authorized member reorder lanes, and MUST
  persist and consistently display that order to every viewer of the board.
- **FR-006**: The system MUST block deleting a lane that still contains one or more
  cards, and MUST communicate that the cards need to be moved out first.
- **FR-007**: The system MUST let an authorized member delete a lane that contains
  zero cards.
- **FR-008**: Lane assignment MUST NOT alter, gate, or otherwise interact with an
  Idea's existing governed lifecycle state (feature 006) — it is a separate,
  board-scoped organizational concern with no effect on that state machine.
- **FR-009**: The existing idea-state filter (feature 009) MUST continue to work
  unchanged and MUST compose with lane grouping — narrowing the cards shown inside
  each lane rather than removing the lane grouping itself.
- **FR-010**: Authorization for every lane action (create, rename, reorder, delete,
  assign) MUST reuse the exact capability boundary that already governs adding,
  moving, and linking cards on the board today (feature 009) — no new capability is
  introduced by this feature.
- **FR-011**: Every new user-facing string introduced by this feature MUST have both
  `en-US` and `pt-BR` translations.
- **FR-012**: Brainstorm boards and cards that exist before this feature ships MUST
  continue to work unchanged, with every existing card starting unassigned.

### Key Entities

- **Lane**: A named, orderable group scoped to one Project's Brainstorm board (one
  board per Project, per feature 009). Represents either a status-like column or a
  free-form thematic cluster — the same concept serves both purposes, distinguished
  only by how a member chooses to name and use it. Not shared across boards/Projects.
- **Card-to-lane assignment**: Each existing Brainstorm card optionally belongs to at
  most one Lane; belonging to none is a normal, first-class state — rendered as the
  default "unassigned" group, not treated as incomplete or erroneous.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every card on a Brainstorm board is either inside a named lane or
  visibly grouped in the default "unassigned" area — 0% of cards render with no
  organizational context.
- **SC-002**: A member can create a lane and assign an existing card to it in under
  10 seconds.
- **SC-003**: 100% of attempts to delete a non-empty lane are blocked with a clear
  next step — matching the zero-data-loss guarantee already established for Board
  columns (feature 007).
- **SC-004**: Applying the existing state filter together with lane grouping shows
  exactly the cards that filter alone would show, scoped per lane, with no new error
  states beyond "this lane currently has no matching cards."

## Assumptions

- **A lane belongs to exactly one board (Project)**: matches the existing 1:1
  Board:Project relationship already established in feature 009 — lanes are not
  shared or reused across Projects.
- **A card belongs to at most one lane**: no multi-lane tagging in this feature.
  Broader multi-label or AI-assisted categorization is deliberately out of scope —
  that capability is reserved for the separate, later AI brainstorm-analysis phase
  of this same roadmap.
- **"Categories" from the original request are already covered**: Ideas already
  carry a free-form `tags` field (feature 006). This feature does not introduce a
  second, competing tagging mechanism — lanes solve the "status/cluster/column"
  half of the request, existing tags already solve "category."
- **Lane deletion is blocked while non-empty, not auto-reassigning**: mirrors the
  existing Board Column deletion rule (feature 007) exactly, for consistency with an
  established codebase pattern rather than introducing a new one.
- **No new RBAC capability is introduced**: lane management and card assignment
  reuse the existing Brainstorm-board edit capability that already gates card and
  edge mutations (feature 009).
- **AI-assisted grouping, duplicate detection, viability/risk analysis, and
  proposal generation are explicitly out of scope**: those are reserved for the
  later AI brainstorm-analysis phase of the same roadmap, which will build on the
  Lane structure this feature introduces rather than duplicate it.
