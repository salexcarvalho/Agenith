# Phase 1 Data Model: Invitation Discovery & Tenancy Switcher

No new tables, no migration. All changes are additive query parameters/response fields and
new `AuthorizationAuditEventType` enum members.

## Entity changes

### `AuthorizationAuditEventType` (`memberships/domain/entities.py`)

New members: `PROJECT_ARCHIVED = "project_archived"`, `PROJECT_RESTORED = "project_restored"`.

### `ProjectResponse` (`projects/api/router.py`, existing Pydantic model)

New field: `archived_at: datetime | None = None`.

## New read/write shapes (no new domain entities)

- **My invitations**: a filtered query over the existing `ProjectInvitation` table
  (`invitee_user_id`, `state='approved'`, `expires_at > now`), joined with `Project.name` for
  display. Not a new entity.
- **Invitee lookup**: a filtered read over the existing `User` table by email, gated by
  existing `Capability.PROPOSE_INVITATION` on a specific Project. Not a new entity.
- **Archived Project visibility**: existing `Project.archived_at`, newly exposed via an
  additive `include_archived` query parameter and `ProjectResponse.archived_at` field.
- **Organization/Workspace fallback selection** (frontend only): ephemeral component state in
  `MembersList.tsx`, not persisted like the project selector's `localStorage` key — reselecting
  after navigating away is acceptable since this is the zero-Project fallback path, not the
  primary flow.

## State transitions

`Project.archived_at`: `null → timestamp` (archive, existing) and now `timestamp → null`
(restore, new) — both gated by the caller holding `PROJECT_MANAGER` on that Project, both
now audited.
