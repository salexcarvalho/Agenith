# Quickstart: Brainstorm Web

## Prerequisites

- 003 (Organization/Workspace/Project), 004 (RBAC/membership), 005 (i18n/theme shell), 006 (Ideas),
  008 (Files/storage placeholder for future attachment hooks — not directly exercised here) design
  artifacts available; this feature's own backend/frontend not yet implemented.
- A Project with at least one authorized member and at least one Idea (006) to link.

## Validation Scenario 1 — Create and position a card (User Story 1)

1. As an authorized Project member, `GET /api/projects/{project_id}/brainstorm/canvas` — canvas
   auto-created if absent, empty `cards`/`edges`.
2. `POST .../brainstorm/cards` with `{ "position_x": 100, "position_y": 100, "idea": { "mode":
   "existing", "idea_id": "<an existing Idea in this Project>" } }` — expect 201.
3. `POST .../brainstorm/cards` with an `idea_id` from a *different* Project — expect 400 (FR-003).
4. `PATCH .../brainstorm/cards/{card_id}` with a new position — expect 200, position updated.

## Validation Scenario 2 — Edges (User Story 2)

1. Create two cards (as above).
2. `POST .../brainstorm/edges` with both `from_card_id`/`to_card_id` — expect 201.
3. Attempt an edge with a `to_card_id` belonging to a different Project's canvas (requires direct
   API manipulation) — expect 400 (FR-007).
4. `DELETE .../brainstorm/edges/{edge_id}` — expect 204; edge no longer in canvas GET response.

## Validation Scenario 3 — Layout persistence (User Story 4)

1. Member A arranges 3 cards and 1 edge.
2. Member B (different session, same Project) calls `GET .../brainstorm/canvas` — expect identical
   positions/edges to what Member A arranged (SC-001).

## Validation Scenario 4 — Filters and Idea navigation (User Story 3)

1. With cards referencing Ideas in different lifecycle states, `GET
   .../brainstorm/canvas?idea_state=IN_REVIEW` — expect only matching cards.
2. From a card, navigate to `idea_id`'s detail view (006's existing UI) — expect the same Idea
   record, comments, and history as shown in 006's own Idea detail page (research.md Decision 2 —
   no separate canvas comment thread exists).

## Validation Scenario 5 — Tenant isolation

1. As a user without access to the Project, `GET /api/projects/{project_id}/brainstorm/canvas` —
   expect 404 (not 403), identical to the 404 returned for a nonexistent Project (FR-016).

## Expected Outcome

All scenarios pass without any AI provider call being made (FR-014's hook stays inert), and without
any card comment/history data existing outside 006's `IdeaComment`/`IdeaTransition` tables.
