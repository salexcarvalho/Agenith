# API Contract: Brainstorm

All endpoints require an authenticated session (`get_current_session`, reused from 001/002) plus
Project-membership authorization (004's capability matrix, extended). All Project-scoped 404s are
non-enumerating (FR-016): a user without access sees the same 404 whether the Project, canvas,
card, or edge exists or not.

## GET /api/projects/{project_id}/brainstorm/canvas

Returns the Project's canvas (auto-created on first access if absent — see quickstart.md), with all
cards and edges, each card annotated with its Idea's current lifecycle state (for filter rendering,
FR-010) and `ai_validation_ref` (always null, FR-014).

**200** `{ "canvas_id", "cards": [{ "id", "idea_id", "idea_title", "idea_state", "position_x",
"position_y", "ai_validation_ref", "updated_at" }], "edges": [{ "id", "from_card_id", "to_card_id"
}] }`

**404** No Project access (non-enumerating).

## POST /api/projects/{project_id}/brainstorm/cards

Creates a card. Body: `{ "position_x", "position_y", "idea": { "mode": "new", "title", ... } | {
"mode": "existing", "idea_id" } }`.

**201** Card representation (as in GET).

**400** `idea_id` references an Idea outside this Project (FR-003).

**404** No Project access.

## PATCH /api/projects/{project_id}/brainstorm/cards/{card_id}

Updates position. Body: `{ "position_x", "position_y", "updated_at" }` — `updated_at` is the
client's last-known value, used server-side only to attribute the write timestamp for FR-009's
per-card last-write-wins resolution (not an optimistic-lock precondition — the write always
applies, consistent with the accepted last-write-wins model, not 007's reject-on-conflict model).

**200** Updated card representation.

**404** No Project access, or card not found in this canvas.

## DELETE /api/projects/{project_id}/brainstorm/cards/{card_id}

Removes the card (and any edges referencing it) from the canvas. Does not affect the underlying
Idea (FR-005).

**204** No content.

**404** No Project access, or card not found.

## POST /api/projects/{project_id}/brainstorm/edges

Creates an edge. Body: `{ "from_card_id", "to_card_id" }`.

**201** Edge representation.

**400** `from_card_id`/`to_card_id` do not both belong to this Project's canvas (FR-007), or
`from_card_id == to_card_id`.

**404** No Project access.

## DELETE /api/projects/{project_id}/brainstorm/edges/{edge_id}

**204** No content.

**404** No Project access, or edge not found.

## GET /api/projects/{project_id}/brainstorm/canvas?idea_state={state}

Filter query param on the canvas GET endpoint (FR-010) — same response shape, `cards` restricted to
matching Idea lifecycle state. Filtering is client-visible only (hides, does not delete/alter
data), but implemented server-side here as a convenience; the Web UI MAY alternatively filter
client-side from the unfiltered GET response — either satisfies FR-010, left as an implementation
choice for `/speckit-tasks`/implementation, not a contract requirement.
