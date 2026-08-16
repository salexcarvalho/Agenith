# Quickstart: Invitation Discovery & Tenancy Switcher

## Backend

```bash
cd apps/api
AGENITH_TEST_DATABASE_URL="postgresql+psycopg://test:test@localhost:55432/test" \
  .venv/bin/python -m pytest tests/memberships/ tests/projects/ -v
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

1. Invite user B to Project A, approve it as PM → B opens Settings > Account > "My invitations" → sees Project A, accepts.
2. Invite user B to Project A but do NOT approve → B's "My invitations" stays empty.
3. Propose an invitation typing B's email → invitation created against B's account, identical to ID-based.
4. Propose an invitation with an unregistered email → clear "no account found" error, no invitation created.
5. Archive a Project as PM → it disappears from the default list, reappears in a distinct "Archived" section in Settings > Tenancy.
6. Restore it → reappears in the default project switcher and listings.
7. A user with an Organization but zero Projects opens Members → sees an Organization/Workspace picker instead of a dead empty state, and can reach Organization/Workspace member management.
