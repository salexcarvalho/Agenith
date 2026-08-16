# Phase 0 Research: Invitation Discovery & Tenancy Switcher

## Decision 1: "My invitations" query shape

**Decision**: New repository method `list_pending_invitations_for_invitee(user_id) ->
list[ProjectInvitation]`, filtering `invitee_user_id = user_id AND state = 'approved' AND
expires_at > now()`, joined with `ProjectModel` to include the Project name in the response
(the invitee has no Project membership yet, so they cannot otherwise resolve a name from
`project_id` alone). New route `GET /invitations/mine` in `memberships/api/router.py`
(top-level, not Project-scoped, since it spans every Project the caller was invited to).

**Rationale**: `state = 'approved'` matches spec FR-002 exactly — a still-`pending` invitation
has nothing for the invitee to do until a Project Manager decides. Filtering `expires_at > now`
server-side (not just client-side) keeps the list itself trustworthy without relying on the
accept endpoint's own expiry check as the only guard.

**Alternatives considered**: Reusing `list_invitations_for_project` per-Project and having the
client fan out — rejected, the client would need to already know which Projects to check,
which is exactly the discovery problem this feature solves.

## Decision 2: Email-based invitee lookup

**Decision**: `GET /projects/{project_id}/invitations/lookup?email=...` in
`memberships/api/router.py`, gated by the exact same `Capability.PROPOSE_INVITATION` check
`POST /projects/{project_id}/invitations` already performs. Returns `{user_id, email}` on a
match, `404` otherwise (project-scoped 404-not-403 convention already used everywhere else in
this router for "caller lacks visibility into this fact").

**Rationale**: Scoping the lookup per-Project (not a global `/users/lookup`) means the exact
same authorization gate as invitation proposal applies — there is never a code path where
someone can query this without already being allowed to invite into that specific Project
(FR-005). A global directory endpoint was rejected outright as unnecessary scope expansion.

**Alternatives considered**: Returning `null`/`200` for no-match to avoid a `404` — rejected;
every other capability-gated lookup in this codebase (e.g. membership checks) already uses
`404` for "caller can't see this," so a `404` here is the established idiom, not enumeration
risk (the caller already has proposal authority on this Project, which is the sensitive gate).

## Decision 3: Archived Project visibility and restore

**Decision**: Add an `include_archived: bool = False` query parameter to
`GET /workspaces/{workspace_id}/projects`, threading through the already-existing
`include_archived` parameter on `ProjectRepository.list_visible_in_workspace` (today hardcoded
to `False` at the service layer — the repository already supports it, it was just never wired
up). Add `archived_at: datetime | None` to `ProjectResponse`. Add
`POST /projects/{project_id}/unarchive`, gated identically to `archive` (caller must be
`PROJECT_MANAGER` of that Project), calling a new `RestoreProject` service that mirrors
`ArchiveProject` exactly (`update(project_id, archived_at=None, updated_at=now)`).

**Rationale**: The repository-layer support already existed and was simply never exposed —
this is the narrowest possible fix, not a redesign. Restoring via the same `PROJECT_MANAGER`
role check as archiving satisfies FR-007's "same authorization boundary" requirement exactly.

**Real finding, fixed alongside this**: neither `archive_project` nor (necessarily) the new
`restore` wrote an audit event before this feature — `AuthorizationAuditEventType` had no
`PROJECT_ARCHIVED`/`PROJECT_RESTORED` entries at all. Both are added now so the two mirror
actions are symmetric (Constitution XII).

## Decision 4: Organization/Workspace reachability without a Project

**Decision**: No new backend route. `GET /organizations` and `GET /workspaces?organization_id=`
already exist and already power `TenancyManagement.tsx`. The actual bug is client-side:
`MembersList.tsx` derives `organizationId`/`workspace_id` **exclusively** from
`useTenancyContext()`'s currently-selected Project (`current`), so a caller with an Organization
but zero Projects anywhere can never reach `OrganizationMembers`/`WorkspaceMembers` at all —
the whole Members page renders only its `status === 'empty'` branch. Fix: when
`status !== 'ready'` (no Project selected), `MembersList.tsx` falls back to a small
Organization → Workspace picker (reusing `listOrganizations`/`listWorkspaces`, the same calls
`TenancyManagement.tsx` already makes) so `OrganizationMembers`/`WorkspaceMembers` remain
reachable independent of Project selection, satisfying FR-009.

**Rationale**: The persistent Project selector (023/024) is left completely unchanged — this
adds a narrower fallback path for the specific dead-end case the spec identifies, rather than
building a parallel global Org/Workspace switcher in the shell (rejected as scope beyond what
the confirmed gap actually requires — the audit's own wording was "workspace-member
administration remain[s]," which this closes directly).

**Alternatives considered**: A new global Organization/Workspace switcher in `Topbar.tsx`
alongside the project selector — rejected as larger surface area than the confirmed gap
justifies; the persistent project selector already covers the common case (a caller who has
at least one Project), and this feature's real, evidenced gap is specifically the zero-Project
case.
