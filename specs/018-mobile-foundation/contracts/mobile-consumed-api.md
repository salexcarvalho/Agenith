# API Contract: Mobile Foundation (Consumed Endpoints, None New)

This feature introduces zero new backend API endpoints (FR-001, FR-013). It documents which
existing contracts the mobile client consumes.

## From 002 (Identity/Authentication — already implemented)

- Sign-in (email/password)
- Sign-out (current session)
- Session/token validation (implicit on every authenticated call — a 401 response triggers FR-004's
  redirect-to-sign-in behavior)
- Account preferences (language, theme) — read at app load to satisfy FR-008/FR-009

## From 003 (Organizations/Workspaces/Projects — provisional)

- List Organizations (for the authenticated user)
- List Workspaces (within an Organization)
- List Projects (within a Workspace)
- Get Project (for the minimal overview screen, FR-006)

All of the above are read-only from the mobile client's perspective in this feature — no
create/update/delete actions are performed by mobile in this feature's scope (that begins in 019).

## Non-enumeration behavior

All 002/003 endpoints already implement non-enumerating denial (verified in 003/004's own specs
this session) — the mobile client's error-handling (FR-011) must correctly distinguish a 404 (no
access) from a 5xx (unexpected error) using the same status-code semantics Web already relies on,
not reinterpreting them differently.
