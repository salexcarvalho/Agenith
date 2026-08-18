# Quickstart: Brainstorm Workspace

## Backend

```bash
cd apps/api
AGENITH_TEST_DATABASE_URL="postgresql+psycopg://test:test@localhost:55432/test" \
  .venv/bin/python -m pytest tests/brainstorm/ -v
.venv/bin/ruff check src tests
.venv/bin/mypy src
```

## Frontend

```bash
cd apps/web
npx vitest run
npx tsc --noEmit
npm run build
```

## Manual scenarios

1. Open a Project's Brainstorm board with no lanes → every existing card renders in
   a single "Unassigned" group, nothing hidden.
2. Create a lane named "Ready to plan" → it appears as an empty group.
3. Assign an existing card to that lane → it moves out of "Unassigned" into "Ready
   to plan".
4. Create a second lane, drag/assign a card into it, then move the same card back to
   the first lane → it appears only in the lane it was most recently assigned to.
5. Unassign a card from a lane → it returns to "Unassigned".
6. Rename a lane → the new name shows immediately, everywhere the lane appears.
7. Reorder two lanes → the new order persists after a page reload.
8. Try to delete a lane that still holds a card → blocked, with a message to move
   the cards out first (`409 lane_has_cards`).
9. Delete an empty lane → it disappears and is no longer offered as an assignment
   target.
10. Apply the existing idea-state filter (feature 009) with lanes populated → each
    lane still shows, narrowed to matching cards; a lane with zero matches shows an
    empty-lane notice rather than vanishing.
11. As a Project member without `BRAINSTORM_EDGE_MANAGE`/`BRAINSTORM_CARD_EDIT` (e.g.
    a `VIEWER`), open the board → lanes and card placement are visible, but create/
    rename/reorder/delete/assign controls are unavailable or return `404` if called
    directly.
12. Confirm an `Idea`'s own state badge and its lifecycle transition controls
    (feature 006) are completely unaffected by any lane action performed on it.
