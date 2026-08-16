# API → Frontend Parity Audit

**Date**: 2026-08-16  
**Scope**: all 133 FastAPI route declarations under `apps/api/src/agenith` compared with reachable web surfaces and web API clients. Mobile-only and service-internal contracts are classified separately; they are not falsely reported as missing web pages.

## Result

The backend is **not yet 100% represented by complete web journeys**. Most project work surfaces are connected, but tenancy administration and several secondary mutation paths remain incomplete. The gaps below are product gaps, not merely missing navigation links.

| API family | Web status | Evidence / remaining gap |
|---|---|---|
| Identity | Covered | Register, verify, login/logout, password reset, password change, individual session revocation, and "sign out everywhere" (`POST /auth/logout-all`) are all reachable (feature 026). |
| User profile/preferences | Covered | Account name/avatar/password and locale/theme preferences are reachable in Settings. |
| Organizations | Partial | Organization list/create are reachable in Settings. Organization switching UX beyond the persistent project selector remains open (out of scope, no new backend contract exists for it). |
| Workspaces | Covered | Workspace list/create/read/update/archive and member role management (`PATCH /workspaces/{id}/members/{user_id}`) are reachable (feature 026). Cross-workspace switching UX beyond the project selector remains open. |
| Projects | Partial | Project list/create/update/archive and a persistent project selector are reachable. Organization/workspace-aware switching and archived-project handling remain open. |
| Organization/project membership | Covered | Organization OWNER/ADMIN role editing and Project Manager role/approver editing/revocation are reachable. Account deactivate/reactivate/delete plus ownership transfer are implemented (feature 025). |
| Invitations/audit | Partial, now reachable | Project proposal, approval, rejection, cancellation and organization authorization audit are composed in Members. Acceptance still requires a known invitation ID; the API has no "my invitations" discovery route or email-based invitee lookup — this remains open, no new backend contract exists for it (explicitly out of scope for feature 026 per its Assumptions). |
| Boards/tasks | Covered | Board/column/task CRUD and movement, checklist, comments, dependencies and activity are displayed. Task comment edit/delete is now exposed (feature 026). |
| Brainstorm | Covered | Canvas/card/edge create, update and removal are reachable. |
| Ideas | Covered | List/detail/create, activity, comment creation, edit, state transition and comment edit/delete are all reachable (feature 026). |
| Files | Covered | Upload confirmation, listing, download and deletion are reachable. |
| GitHub | Covered | Organization connection, project repository link, task draft/issue creation/status are composed with server RBAC and approval. |
| Agents/runs | Covered | Catalog, enablement, run creation/history/detail, memory list/grants/retention, cross-project memory read and memory-record deletion are all reachable (feature 026). |
| Approvals | Covered | Policy, inbox, detail, decisions and initiator-only cancellation are reachable (feature 026 also fixed a real authorization gap — cancellation previously had no initiator check server-side). `/internal/approvals/check` is correctly service-internal. |
| SpecKit | Covered | Context, assistance, explicit suggestion decision, export and export history/detail are reachable. |
| Notifications | Covered on web | Inbox/read/preferences are reachable. Device registration/removal is correctly mobile-only. |
| AI administration | Covered | Provider credentials, catalog, workspace overrides, pricing and organization usage dashboard are reachable for admins; a project-scoped raw usage report (`GET /projects/{id}/ai/usage`) is now reachable to any Project member (feature 026). `/projects/{id}/ai/invoke` remains a governed application/service operation, not a standalone page, by design. |
| Health | Infrastructure-only | `/health/live` is consumed by diagnostics and is not a product screen. |

## Confirmed missing product work, ordered by impact

1. ~~Organization/Workspace switcher UX beyond the persistent project selector, and archived-project handling.~~ **Closed by feature 027**: `GET /workspaces/{id}/projects` gained `include_archived`/`archived_at`; `POST /projects/{id}/unarchive` reverses archive (audited, same PM gate as archive); Settings > Tenancy shows and restores archived Projects; Members reaches Organization/Workspace management via a fallback picker when no Project is yet selected.
2. ~~Workspace member list contract plus workspace role-management UI.~~ **Closed by feature 026**: `GET /workspaces/{id}/members` (already existed) plus `PATCH /workspaces/{id}/members/{user_id}` are both reachable now.
3. ~~Discoverable "my invitations" endpoint and accept flow; email-based invitee resolution or an authorized user picker.~~ **Closed by feature 027**: `GET /invitations/mine` (approved, unexpired only) surfaced in Settings > Account; `GET /projects/{id}/invitations/lookup?email=` replaces raw-UUID invitee entry in the invite form, gated by the same `PROPOSE_INVITATION` capability as the ID-based path.
4. ~~Idea edit/transition and comment edit/delete; Task comment edit/delete.~~ **Closed by feature 026**.
5. ~~Approval cancellation, "sign out all sessions", memory-record deletion/cross-project review and project usage report.~~ **Closed by feature 026** — cancellation also received a real authorization fix (initiator-only, previously any Project member could cancel any pending request).
6. ~~Account inactivation/deletion...~~ **Closed by feature 025 (user-lifecycle)**: dedicated spec/plan/tasks shipped; self-service deactivate/reactivate/delete plus Organization ownership transfer implemented with an atomic row-locked last-active-OWNER guard, full audit trail, and anonymization-on-delete that preserves referential integrity. See `specs/025-user-lifecycle/`.

**All six originally-confirmed gaps are now closed** (features 025, 026, 027). See
`specs/027-invitations-tenancy-switcher/` for items 1 and 3, including the real finding fixed
alongside them: `POST /projects/{id}/archive` previously wrote no audit event at all.

## RBAC finding corrected during this audit

Spec 004 requires Organization `OWNER` **or `ADMIN`** to assign Organization roles. The capability matrix previously allowed only `OWNER`, contradicting the specification and contract. `ADMIN` now has `ASSIGN_ORG_ROLE`; the organization roster remains server-scoped and ordinary members receive a distinct forbidden response/state.

## Validation limits

Contract and automated verification can prove reachability, response handling and RBAC. The final authenticated visual inventory is still blocked in this environment because the prescribed computer-use driver cannot start (`--no-sandbox` option failure) and no Chrome DevTools MCP is available. This limitation remains open and is not converted into a pass.
