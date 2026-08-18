# Contracts: Brainstorm Workspace

All routes below extend `apps/api/src/agenith/brainstorm/api/router.py` and follow
its **existing, stricter-than-004 discipline**: unauthorized requests get `404`
uniformly — both "not a Project member at all" and "member but lacks the specific
capability" — never `403`. This mirrors the convention already documented at the top
of that router file and used by every existing brainstorm route; it is intentionally
different from 027's memberships-module 404-vs-403 split, because each module's own
established convention is followed rather than a single global rule.

Every route re-derives the canvas from `project_id` via `get_or_create_canvas` and
verifies the Lane/Card path parameter actually belongs to that canvas before acting
— identical to how existing card/edge routes reject a card/edge from a different
canvas as `404`, not a cross-tenant leak.

## `POST /projects/{project_id}/brainstorm/lanes`

**Authorization**: `Capability.BRAINSTORM_EDGE_MANAGE` on `project_id`.

**Request**:
```json
{ "name": "string" }
```

**Response 201**:
```json
{ "id": "<uuid>", "canvas_id": "<uuid>", "name": "string", "position": "string" }
```

## `PATCH /projects/{project_id}/brainstorm/lanes/{lane_id}`

**Authorization**: `Capability.BRAINSTORM_EDGE_MANAGE` on `project_id`.

**Request** (rename and/or reorder — both optional, at least one required):
```json
{ "name": "string | omit", "position": "string | omit" }
```
`position` is an opaque fractional-rank value the client computes the same way the
existing Board Column reorder UI already does (between two neighboring lanes'
`position` values, or via a sentinel meaning "before first"/"after last").

**Response 200**: same shape as create.

**Errors**: `404` if `lane_id` does not belong to this canvas or caller lacks
capability/membership.

## `DELETE /projects/{project_id}/brainstorm/lanes/{lane_id}`

**Authorization**: `Capability.BRAINSTORM_EDGE_MANAGE` on `project_id`.

**Response**: `204` on success.

**Errors**:
- `404` — lane not on this canvas, or caller unauthorized.
- `409 {"error": {"code": "lane_has_cards", "card_count": <int>}}` — lane still
  holds one or more cards (FR-006); mirrors the existing `ColumnHasTasks` → `409`
  mapping used by `DELETE /boards/{id}/columns/{id}` (007).

## `PATCH /projects/{project_id}/brainstorm/cards/{card_id}/lane`

**Authorization**: `Capability.BRAINSTORM_CARD_EDIT` on `project_id` (identical gate
to `PATCH /projects/{project_id}/brainstorm/cards/{card_id}`, the existing move-card
route).

**Request**:
```json
{ "lane_id": "<uuid> | null" }
```
`null` unassigns the card (moves it back to the default "unassigned" group).

**Response 200**: existing `CardResponse` shape, now including `lane_id`.

**Errors**: `404` if `card_id` or `lane_id` does not belong to this canvas, or caller
unauthorized. A `lane_id` referencing a lane on a *different* canvas is treated as
not-found, exactly like the existing `CrossProjectIdeaLink`/`CrossProjectEdge`
handling for cards/edges.

## `GET /projects/{project_id}/brainstorm/canvas` (existing route, additive response fields)

**Response 200** gains a `lanes` array, ordered by `position`:
```json
{
  "canvas_id": "<uuid>",
  "lanes": [
    { "id": "<uuid>", "canvas_id": "<uuid>", "name": "string", "position": "string" }
  ],
  "cards": [
    { "...": "existing fields, plus:", "lane_id": "<uuid> | null" }
  ],
  "edges": ["..."]
}
```
No breaking change (Constitution XVII) — `lanes` and `CardResponse.lane_id` are
purely additive; a client that ignores both continues to work exactly as before.
