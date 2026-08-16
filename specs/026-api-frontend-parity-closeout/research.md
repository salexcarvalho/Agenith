# Phase 0 Research: API-Frontend Parity Closeout

No `NEEDS CLARIFICATION` markers — every item reuses an established codebase pattern. This
records, per gap, which existing backend contract it targets and which existing frontend
pattern it follows, confirmed by reading the current source before writing this plan.

## Decision 1: Workspace member role management (US1)

**Decision**: Add `updateWorkspaceMember(workspaceId, userId, role)` to `membersClient.ts`
following the exact shape of the already-working `updateOrganizationMember`. Add a role-edit
dialog to `WorkspaceMembers.tsx` following `OrganizationMembers.tsx`'s existing edit-dialog
pattern (`ds-dialog`, role `<select>`, `Capability.ASSIGN_WORKSPACE_MEMBER_ROLE`-gated
visibility inferred from a successful list load, matching how `OrganizationMembers.tsx`
already infers it).

**Backend contract**: `PATCH /workspaces/{workspace_id}/members/{user_id}` (confirmed present
in `memberships/api/router.py`, RBAC already tested in feature 004's suite).

## Decision 2: Idea edit and transition (US1)

**Decision**: Add `updateIdea(ideaId, {title, description, tags})` and
`transitionIdea(ideaId, toState)` to `ideasClient.ts`. `IdeaDetail.tsx` gains an edit form
(reusing the same inline-form pattern as `TaskDetail.tsx`'s existing title/description edit)
and a state `<select>` populated from a fixed valid-transition table matching the Idea state
machine already enforced server-side (feature 006 `research.md`/`data-model.md`) — the client
only needs to avoid offering obviously-invalid options as a UX nicety; the server remains the
enforcement authority per FR-003.

**Backend contract**: `PATCH /ideas/{idea_id}`, `POST /ideas/{idea_id}/transition` (both
present in `ideas/api/router.py`, already tested).

## Decision 3: Idea and Task comment edit/delete (US1 + US2)

**Decision**: Add `updateIdeaComment`/`deleteIdeaComment` to `ideasClient.ts` and
`updateTaskComment`/`deleteTaskComment` to `tasksClient.ts`. Both `IdeaDetail.tsx` and
`TaskDetail.tsx` gain edit/delete controls shown only when
`comment.author_user_id === currentUserId` — `currentUserId` is already available in both
components via the existing session/identity context used elsewhere in the shell (Topbar
identity, feature 023). `TaskDetail.tsx`'s `CommentDto` already models `edited_at`/`deleted_at`
(seen in `tasksClient.ts`); `IdeaDetail.tsx`'s comment DTO needs the same two fields added,
mirroring the Task shape exactly since both features share the same comment-lifecycle backend
pattern (feature 006/007 built on the same base).

**Backend contract**: `PATCH`/`DELETE /ideas/{idea_id}/comments/{comment_id}`,
`PATCH`/`DELETE /tasks/{task_id}/comments/{comment_id}` (all present, feature 006/007).

## Decision 4: Approval cancellation (US2)

**Decision**: Add `cancelRequest(projectId, requestId)` to `approvalsClient.ts`. Add a Cancel
action to `ApprovalDetail.tsx`, shown only when the viewing user is the request's
`initiator_user_id` (already present on `RequestDetailDto` per the client's existing
interfaces) and the request has no recorded decision yet (`decisions.length === 0`, using data
already fetched).

**Backend contract**: `POST /projects/{project_id}/approvals/requests/{request_id}/cancel`
(present in `approvals/api/router.py`, feature 013).

## Decision 5: Project memory record deletion and cross-project review (US3)

**Decision**: Add `deleteMemoryRecord(projectId, recordId)` and
`fetchMemoryFrom(projectId, sourceProjectId)` to `agentsClient.ts`. Extend
`MemoryGrantPanel.tsx` (already the memory-management surface, feature 014) with a delete
action per record row and a "review memory from…" sub-section that lists source projects with
an active inbound grant and, on selection, calls `fetchMemoryFrom`.

**Backend contract**: `DELETE /projects/{project_id}/memory/{record_id}`,
`GET /projects/{project_id}/memory/from/{source_project_id}` (present in `agents/api/router.py`,
feature 014).

## Decision 6: Project-scoped AI usage report (US3)

**Decision**: Add `fetchProjectUsage(projectId)` to `aiAdminClient.ts`. New
`ProjectUsageReport.tsx` component, small and read-only (request count + estimated cost),
mirroring `UsageDashboard.tsx`'s existing rendering pattern but scoped to one project instead
of an organization. Placed in the Project's own navigation (not the org-wide AI admin area,
since this view does not require `AI_CATALOG_VIEW`/admin capability — the server's existing
project-scoped RBAC on the endpoint is the only gate).

**Backend contract**: `GET /projects/{project_id}/ai/usage` (present in `ai/api/router.py`,
feature 011).

## Decision 7: Sign out everywhere (US4)

**Decision**: `logoutAll()` already exists in `authClient.ts` (feature 002) but has no UI
trigger. Add a button to `AuthShell.tsx`'s `sessions` view, next to the existing single
`logout` button, calling `logoutAll()` and returning to the `login` view on success.

**Backend contract**: `POST /auth/logout-all` (present, already has a client function — this
is purely a missing UI trigger, the narrowest gap in the set).
