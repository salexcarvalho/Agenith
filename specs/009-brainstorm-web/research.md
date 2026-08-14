# Research: Brainstorm Web

## Decision 1: Canvas rendering approach — plain SVG/CSS transforms, no whiteboard library

**Decision**: Render cards as absolutely-positioned DOM elements inside a pannable/zoomable
container (CSS `transform: translate()/scale()`); render edges as an SVG overlay layer computing
line coordinates from card positions.

**Rationale**: Backlog brief's explicit non-goals ("full Miro parity", "complex freehand drawing")
and the spec's own "not a full design tool" framing (PRD §9) mean this feature needs pan/zoom/drag +
simple line edges, not a general-purpose canvas engine. At expected per-Project card counts (tens,
not thousands), plain DOM+SVG performs adequately without virtualization.

**Alternatives considered**: A dedicated canvas/whiteboard library (e.g., a `<canvas>`-based
graph-rendering package) — rejected per the codebase-wide "no new dependency unless genuinely
needed" precedent (003-008's research.md each reached the same conclusion for their own scope); a
library would also make FR-018's keyboard-operability requirement harder to satisfy than
standard DOM elements with native focus/tab-order support.

## Decision 2: Card comments reuse 006's `IdeaComment` — no new comment table

**Decision**: A card's comments are its referenced Idea's comments — the canvas UI simply displays
006's existing `IdeaComment` list for the linked Idea and posts new comments through 006's existing
endpoint. No `BrainstormCardComment` table or endpoint is built.

**Rationale**: PRD §9 lists "comments" and "approval/decision history" as card fields, but a card is
defined (FR-002/FR-003) as always referencing exactly one Idea — duplicating comment storage would
create two divergent comment threads for the same underlying concept (one on the Idea, one on its
canvas card), which is a data-integrity risk with no product value. Every prior feature this session
established a similar "extend, don't duplicate" precedent for shared entities (004's capability
matrix extended not re-invented by 006/007/008; 006/007's per-domain audit-scoping choosing not to
share a table where scopes genuinely differ — here the scope is identical, so sharing is correct).

**Alternatives considered**: A canvas-scoped `BrainstormCardComment` table — rejected as
introducing avoidable duplication and a sync problem (which comment thread is authoritative).

## Decision 3: One `BrainstormCanvas` per Project, not per Board

**Decision**: Exactly one canvas exists per Project; the backlog brief's "per project/board
context" phrasing is satisfied by Project-level scoping.

**Rationale**: Brainstorming (idea-stage, unstructured) and Boards (007, execution-stage, structured
Task tracking) are different lifecycle stages per PRD §9 vs §11 — forcing a canvas-per-Board would
wrongly couple brainstorming to a specific execution board, and a Project may have zero or many
Boards (007) independent of whether brainstorming has happened. Ideas (006) are already
Project-scoped, and cards reference Ideas 1:1, so Project-scoping is the natural fit.

**Alternatives considered**: Canvas-per-Board — rejected as an unjustified coupling with no support
in PRD §9's text, and no requirement in the backlog brief demands multiple canvases per Project.

## Decision 4: No new dependency

**Decision**: No new backend or frontend package is introduced by this feature.

**Rationale**: Backend needs are plain CRUD + a same-Project foreign-key check (matching 007's
Task-Idea link pattern, no new library). Frontend canvas needs are met by CSS transforms + SVG
(Decision 1). Consistent with every prior feature's research.md reaching the same conclusion for
its own scope.

**Alternatives considered**: N/A — no candidate dependency met a genuine unmet need.
