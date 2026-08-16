# Quickstart: API-Frontend Parity Closeout

## Backend fix validation (approval cancellation authorization)

```bash
cd apps/api
AGENITH_TEST_DATABASE_URL="postgresql+psycopg://test:test@localhost:55432/test" \
  .venv/bin/python -m pytest tests/approvals/ -v
.venv/bin/ruff check src tests
.venv/bin/mypy src
```
Expect: existing approval suite still green, plus a new
`test_cancel_request_forbidden_for_non_initiator` passing.

## Frontend validation (all 8 gaps, one command)

```bash
cd apps/web
npx vitest run
npx tsc --noEmit
npm run build
```

## Manual scenario checklist (matches spec.md acceptance scenarios)

1. Workspace ADMIN changes a member's role from the Workspace member list → role updates in place.
2. Edit an Idea's title/description/tags → detail view reflects change, activity shows nothing new (edit isn't a tracked event type, matching existing Task edit behavior).
3. Transition an Idea to a valid next state → state updates, activity shows a `transition` entry.
4. Edit/delete your own Idea comment → reflected; a different user sees no controls on it.
5. Edit/delete your own Task comment → reflected; a different user sees no controls on it.
6. Cancel your own pending Approval Request → status becomes `cancelled`, disappears from the approver's active inbox filter.
7. Attempt to cancel a pending Approval Request you did not initiate → rejected (403), confirming the authorization fix.
8. Attempt to cancel a request that already has a decision → rejected (409, pre-existing behavior).
9. Delete a Project Memory record → disappears from the list.
10. Review memory from a source project via an active grant → source project's records shown, distinct from the current project's own list.
11. Open a project's AI usage report → request count and total estimated cost shown (zero-state if no usage yet).
12. Click "sign out everywhere" with 2+ active sessions → all sessions terminated, browser returns to login.
