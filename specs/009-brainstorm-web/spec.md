# Feature Specification: Brainstorm Web

**Feature Branch**: `009-brainstorm-web`

**Created**: 2026-08-13

**Status**: Draft

## Clarifications

### Session 2026-08-13

- Q: Does FR-009's last-write-wins concurrency resolution apply per-card or as a whole-canvas save? → A: Per-card — updates to different cards by different members must both apply independently; last-write-wins only arbitrates concurrent edits to the *same* card. (FR-009 rewritten accordingly.)
- Q: Do card comments reuse 006's `IdeaComment` mechanism directly, or need a canvas-scoped variant? → A: Reuse 006's `IdeaComment` directly via the card's Idea reference — confirmed as already the spec's stated design (FR-013, Assumptions), no canvas-scoped comment storage is built. No spec change needed; recorded here to close the open question.

**Input**: User description: "Build the simplified web spatial canvas for ideas, relations and
collaborative project brainstorming. Sources: PRD §9 (Brainstorm — simplified spatial canvas
inspired by digital whiteboards, not a full design tool; cards support position/dimensions,
title/description, type/category, tags, links/edges, comments, author/timestamps,
conversion/reference to Idea, AI validation request, approval/decision history; mobile shows/edits
simplified content, full freeform canvas stays Web-first), Constitution II/III (human-owned
decisions), IV (tenant isolation), XIII/XIV (i18n, accessible theme). In scope: canvas with
pan/zoom, Idea cards with X/Y positions, create/link/open existing project ideas, relations/edges
between cards, persist layout per Project/Board context, basic filters and navigation to idea
detail. Out of scope: full Miro parity, complex freehand drawing, mobile full canvas editing,
realtime multiplayer cursors. AI validation request (PRD §9) is built as a structural
extensibility hook only in this feature — no AI provider calls happen here, consistent with
006/007/008's established pattern (human-confirmed via AskUserQuestion this session, since 010/011
AI provider integration is not yet built). Comments and approval/decision history on cards remain
in scope, reusing 006's Idea comment/history mechanisms where a card is linked to an Idea, rather
than building a second parallel comment system. Dependencies 006-ideas, 008-files-storage,
005-i18n-theme-design-system — all prepared this session, provisional pending human review."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Project member creates and positions idea cards on a canvas (Priority: P1)

An authorized Project member opens a Project's brainstorm canvas, pans/zooms to navigate it, and
creates a card representing an Idea at a chosen position — either a brand-new Idea or a reference to
an existing one from the Project's Idea list (006).

**Why this priority**: The canvas and cards are the entry point of the entire feature; nothing else
(relations, filters, layout persistence) has meaning without a positioned card existing first.

**Independent Test**: Can be fully tested by a Project member panning/zooming an empty canvas,
creating a card at a chosen position, confirming it's linked to an Idea (new or existing), and
confirming its position is recorded.

**Acceptance Scenarios**:

1. **Given** an authorized Project member viewing an empty brainstorm canvas, **When** they pan and
   zoom, **Then** the canvas viewport changes accordingly without any server round-trip required for
   the pan/zoom interaction itself.
2. **Given** the canvas, **When** a member creates a card at a chosen position and provides a new
   Idea's title, **Then** a new Idea is created (via 006's mechanism) and a card referencing it
   appears at that position.
3. **Given** the canvas and an existing Idea in the Project not yet represented on it, **When** a
   member adds a card referencing that existing Idea, **Then** the card appears at the chosen
   position without creating a duplicate Idea.
4. **Given** a card on the canvas, **When** a member drags it to a new position, **Then** the new
   position is persisted.
5. **Given** an attempt to add a card referencing an Idea from a *different* Project, **When**
   submitted, **Then** the system rejects it — a card's Idea reference MUST stay within the same
   Project's tenant boundary (Constitution IV, consistent with 007's Task-Idea link constraint).

---

### User Story 2 - Project member relates cards with edges (Priority: P2)

An authorized Project member draws a relation (edge) between two cards on the canvas, expressing
that the underlying Ideas are connected in some way, and can remove a relation that no longer
applies.

**Why this priority**: Second priority — relations add value once multiple cards exist (Story 1),
consistent with 007's dependency-declaration story being sequenced after core Task creation.

**Independent Test**: Can be fully tested by creating two cards and drawing an edge between them,
confirming it's visible and persisted, then removing it.

**Acceptance Scenarios**:

1. **Given** two cards on the same canvas, **When** a member draws an edge between them, **Then**
   the relation is persisted and visible to other members viewing the canvas.
2. **Given** an existing edge, **When** a member removes it, **Then** it is no longer shown or
   persisted.
3. **Given** an attempt to draw an edge between two cards from *different* Projects' canvases (not
   possible through the normal UI, but MUST be rejected server-side regardless), **When** attempted,
   **Then** the system rejects it — an edge MUST connect two cards within the same Project (Edge
   Cases).

---

### User Story 3 - Project member navigates and filters the canvas (Priority: P2)

An authorized Project member applies basic filters (e.g., by Idea lifecycle state or tag) to focus
the canvas on a relevant subset of cards, and navigates from a card directly to its underlying
Idea's detail view (006).

**Why this priority**: Second priority — filtering/navigation add usability once enough cards exist
to need them (Story 1), but the canvas has baseline value without them for a small card count.

**Independent Test**: Can be fully tested by creating several cards with varying Idea states/tags,
applying a filter, confirming only matching cards remain visible, and clicking through to an Idea's
detail view.

**Acceptance Scenarios**:

1. **Given** a canvas with cards representing Ideas in different lifecycle states, **When** a member
   filters by state, **Then** only matching cards are shown; the rest are hidden, not deleted.
2. **Given** a card, **When** a member selects "open idea," **Then** they are navigated to that
   Idea's detail view (006's existing UI/API), preserving the connection between spatial brainstorm
   and structured Idea tracking.
3. **Given** a filter applied, **When** the member clears it, **Then** all cards reappear.

---

### User Story 4 - Canvas layout persists per Project (Priority: P1)

The positions of all cards and the canvas's relations are saved per Project, so that when any
authorized member reopens the canvas — same session or a different one — they see the same spatial
layout previously arranged, not a re-randomized or reset view.

**Why this priority**: Equal priority to Story 1 — a spatial canvas that doesn't remember where
things were placed defeats the purpose of a spatial brainstorming tool; this is not a "nice to have"
on top of Story 1, it's part of what makes positioning meaningful at all.

**Independent Test**: Can be fully tested by one member arranging several cards, another member (or
the same member in a new session) reopening the canvas, and confirming the exact same layout is
shown.

**Acceptance Scenarios**:

1. **Given** a canvas with cards positioned by one member, **When** another authorized Project
   member opens the same canvas, **Then** they see the identical card positions and edges.
2. **Given** a canvas layout, **When** the same member closes and reopens the canvas in a later
   session, **Then** the layout is unchanged from how they (or anyone else) last left it.
3. **Given** two members simultaneously dragging the same card to different positions, **When** both
   updates are processed, **Then** the system resolves deterministically (last-write-wins by
   timestamp, consistent with a spatial canvas's low-stakes conflict tolerance — unlike 007's
   ordered-list conflicts, a card's X/Y position has no "correct" relative order to preserve) without
   corrupting the layout into an invalid state.

---

### Edge Cases

- What happens when the Idea a card references is archived or its lifecycle state changes (006)?
  The card remains on the canvas, reflecting the Idea's current state (e.g., visually distinguishing
  an archived Idea's card) — cards are never automatically removed from the canvas due to Idea state
  changes; removing a card from the canvas is a distinct, explicit action from archiving the
  underlying Idea.
- What happens when the Idea a card references is deleted — not applicable, since 006 has no Idea
  deletion mechanism (only lifecycle states including ARCHIVED, per 006's Edge Cases) — a card's
  referenced Idea is always resolvable.
- What happens when a card is removed from the canvas? The card (and its position/edges) is removed
  from the canvas, but the underlying Idea in 006 is entirely unaffected — removing a card is a
  canvas-only action, never a cascading Idea deletion.
- What happens when a user with no Project access attempts to view or modify a canvas? The system
  MUST deny access without confirming the canvas or Project's existence (non-enumeration, consistent
  with 002-008).
- What happens when an edge is attempted between two cards on different Projects' canvases? Rejected
  server-side (User Story 2 scenario 3) — this can only be attempted via direct API manipulation,
  not through the normal UI, since the UI only ever shows cards from the current canvas.
- What happens if an Idea's owning Project could change after a card references it? Not applicable —
  006 has no Idea-transfer-between-Projects mechanism; an Idea's Project is fixed at creation, so a
  card's Project-match check (FR-003) only needs evaluating at card-creation time, not re-verified
  on every read.
- What happens when two concurrent position updates to the same card carry identical timestamps? The
  system MUST apply a deterministic tie-break (e.g., the update that reaches the database first
  commits, evaluated via the database's natural write ordering) — ties MUST NOT be left unresolved
  or cause both writes to be silently dropped.
- What happens on a viewport narrower than tablet (mobile web browser)? Consistent with the backlog
  brief's explicit "mobile full canvas editing" non-goal and PRD §9's "mobile shows and edits
  simplified brainstorm content" — this feature's full pan/zoom/drag canvas targets desktop and
  tablet (005's established breakpoint); a simplified mobile view is a separate later feature's scope
  (018/019 mobile foundation/project-work), not built here.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a per-Project brainstorm canvas supporting pan and zoom,
  functional at desktop and tablet viewport widths (consistent with 005's established responsive
  baseline).
- **FR-002**: The system MUST allow an authorized Project member to create a card on the canvas at a
  chosen X/Y position, either creating a new Idea (via 006's creation mechanism) or referencing an
  existing Idea already in the same Project.
- **FR-003**: A card's Idea reference MUST be restricted to Ideas within the same Project as the
  canvas — the system MUST reject any attempt to reference an Idea from a different Project
  (Constitution IV, consistent with 007's FR-014 Task-Idea link constraint).
- **FR-004**: The system MUST allow an authorized member to move a card, persisting its new
  position.
- **FR-005**: The system MUST allow an authorized member to remove a card from the canvas without
  affecting the underlying Idea (Edge Cases) — card removal and Idea lifecycle are independent
  actions.
- **FR-006**: The system MUST allow an authorized member to draw a relation (edge) between two cards
  on the same canvas, and to remove an existing edge.
- **FR-007**: An edge MUST connect only two cards belonging to the same Project's canvas — the
  system MUST reject any attempt to create a cross-Project edge (Edge Cases, User Story 2 scenario
  3).
- **FR-008**: The system MUST persist the canvas's full layout (every card's position, every edge)
  per Project, such that any authorized member opening the canvas at any later time sees the same
  layout last saved, not a reset or per-user view.
- **FR-009**: Concurrency resolution is per-card, not whole-canvas: concurrent position updates to
  the *same* card by different members MUST be resolved deterministically (last-write-wins by
  timestamp) without corrupting the canvas into an invalid state (User Story 4 scenario 3); updates
  to *different* cards by different members MUST both apply independently, never one overwriting the
  other's unrelated card. Same-timestamp ties MUST resolve deterministically rather than being left
  unresolved (Edge Cases). This feature's conflict-tolerance model is intentionally simpler than
  007's ordered-list optimistic-concurrency approach, since card position has no relative ordering
  invariant to protect.
- **FR-010**: The system MUST allow an authorized member to apply basic filters (at minimum, by
  Idea lifecycle state) to the canvas, hiding non-matching cards without deleting or altering their
  underlying data.
- **FR-011**: The system MUST allow an authorized member to navigate from a card directly to its
  referenced Idea's detail view (006).
- **FR-012**: A card whose referenced Idea's lifecycle state changes (e.g., becomes ARCHIVED) MUST
  remain on the canvas, visually reflecting the current state, never auto-removed (Edge Cases).
- **FR-013**: The system MUST allow comments on a card, reusing 006's `IdeaComment` mechanism for
  the card's referenced Idea rather than building a second, separate comment system for canvas
  cards — a card's "comments" are its underlying Idea's comments.
- **FR-014**: The card data model MUST include a structural extensibility point — not a functioning
  integration — for a future AI-validation request/result (PRD §9), populated by nothing in this
  feature (human-confirmed scope decision, matching 006/007/008's structural-hooks precedent).
- **FR-015**: The system MUST enforce, server-side, that only an authorized Project member may
  view, create, move, or remove a card/edge on a Project's canvas — authorization is never inferred
  from client input (Constitution IV, reusing 004's capability-check pattern, extended per
  006/007/008's precedent).
- **FR-016**: The system MUST NOT reveal the existence of a canvas, card, or edge to a user without
  valid Project access, consistent with the non-enumeration discipline established in 002-008.
- **FR-017**: All user-facing canvas text (labels, filter options, empty states) MUST be sourced
  from 005's translation catalog — no hardcoded strings (Constitution XIII, extending 005's
  established discipline to this feature's UI).
- **FR-018**: Core canvas interactions (creating a card, opening a card, applying a filter,
  navigating to an Idea) MUST be operable via keyboard, not only mouse/pointer drag (backlog
  acceptance baseline "core interactions are keyboard/mouse accessible," Constitution XIV) — free-
  form drag-positioning MAY remain pointer-primary (consistent with the "not a full design tool"
  framing), but every action MUST have a non-drag alternative path (e.g., a keyboard-operable
  "add card" flow that lets the user specify position numerically or via a default placement).

### Key Entities

- **BrainstormCanvas**: Belongs to exactly one Project (1:1 in this feature's scope — the backlog
  brief does not request multiple canvases per Project; "per project/board context" in the brief
  is satisfied by one canvas per Project, matching 006/007's Project-scoping pattern).
- **BrainstormCard**: Belongs to exactly one Canvas. References exactly one Idea (006) within the
  same Project (FR-003). Has X/Y position, creation timestamps. An `ai_validation_ref`
  extensibility point (FR-014, structural only).
- **BrainstormEdge**: Connects exactly two Cards within the same Canvas (FR-007). Has creation
  timestamp, creator.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of card positions and edges persist correctly across sessions — a layout arranged
  in one session is byte-identical (position-wise) when reopened in a later session, verified by a
  representative test suite.
- **SC-002**: Zero cards reference an Idea outside their own Project, and zero edges connect cards
  across different Projects, verified by a representative negative-path test suite (SC mirrors
  007's SC-001 multi-board-isolation pattern applied to canvases).
- **SC-003**: 100% of Project-scoped canvas read/write requests are authorized server-side; no
  Project-membership check exists only in client-side code.
- **SC-004**: Every core canvas action (add card, open card, filter, navigate to Idea) is completable
  via keyboard alone, verified by a representative accessibility test pass (Constitution XIV,
  extending 005's SC-004 pattern to this feature).
- **SC-005**: A concurrent card-position conflict never leaves the canvas in a state where a card has
  no position or an edge references a nonexistent card, verified by a representative concurrency
  test (FR-009).

## Assumptions

- One `BrainstormCanvas` per Project (not per Board) — the backlog brief's "per project/board
  context" phrasing is interpreted as Project-level scoping, matching how 006 (Ideas) and this
  feature's own Idea-linkage are Project-scoped, not Board-scoped (007's Boards are a distinct,
  narrower construct for Task tracking, not brainstorming).
- "Authorized Project member" for canvas actions follows 004's capability matrix, extended with
  canvas-specific capabilities the same way 006/007/008 each extended it — a plan-level mapping,
  not a new RBAC decision.
- AI validation request (PRD §9) is a structural hook only in this feature (human-confirmed via
  AskUserQuestion this session) — no AI provider integration logic is built here.
- Comments/approval-decision-history on cards reuse 006's `IdeaComment`/lifecycle-transition
  mechanisms via the card's Idea reference, rather than this feature building parallel
  comment/history storage — a card has no comments/history of its own distinct from its Idea's.
- This feature builds on 005/006/008's patterns as provisional dependencies (all prepared this
  session pending human review) — if human review of any of them materially changes
  i18n/shell/Idea/file-attachment shape, this feature requires revalidation.
- Realtime multiplayer cursors are explicitly out of scope (backlog non-goal) — the
  last-write-wins concurrency model (FR-009) is sufficient because this feature does not attempt
  to show other users' live cursor positions or in-progress drags, only the settled result of a
  completed move.
