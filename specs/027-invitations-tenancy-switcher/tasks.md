---

description: "Task list for feature 027 — Invitation Discovery & Tenancy Switcher"
---

# Tasks: Invitation Discovery & Tenancy Switcher

**Input**: Design documents from `/specs/027-invitations-tenancy-switcher/`

**Tests**: Included per Constitution XVI (RBAC negative-path coverage for the two new
capability-gated routes, plus the archive/restore audit symmetry finding).

**Organization**: US1 (my invitations, P1) · US2 (email invite, P2) · US3 (archived projects, P2)
· US4 (org/workspace reachability, P3).

## Phase 1: Setup

- [X] T001 Confirm `agenith-test-pg` running, `apps/api/.venv` active, `apps/web` deps installed

## Phase 2: Foundational

- [X] T002 [P] Add `PROJECT_ARCHIVED`, `PROJECT_RESTORED` to `AuthorizationAuditEventType` in `apps/api/src/agenith/memberships/domain/entities.py`
- [X] T003 Add `record_audit_event(..., AuthorizationAuditEventType.PROJECT_ARCHIVED, ...)` call to `archive_project` route in `apps/api/src/agenith/projects/api/router.py`

**Checkpoint**: audit vocabulary exists before any archive/restore route work.

## Phase 3: User Story 1 — My invitations (P1)

- [X] T004 [P] [US1] Add `list_pending_invitations_for_invitee(user_id) -> list[tuple[ProjectInvitation, str]]` (invitation + project name) to `apps/api/src/agenith/memberships/infrastructure/repository.py`
- [X] T005 [US1] Implement `list_my_invitations(db, user_id)` application service in `apps/api/src/agenith/memberships/application/list_my_invitations.py`
- [X] T006 [US1] Add `GET /invitations/mine` route to `apps/api/src/agenith/memberships/api/router.py` per contracts/new-endpoints.md
- [X] T007 [P] [US1] Contract tests in `apps/api/tests/memberships/test_my_invitations.py`: approved invitation appears; pending (not yet approved) excluded; expired excluded; accept-from-list still works via existing accept route
- [X] T008 [P] [US1] Add `fetchMyInvitations()` to `apps/web/src/features/members/api/membersClient.ts`
- [X] T009 [US1] Build `apps/web/src/features/members/MyInvitations.tsx`: list + accept action (reuses existing accept endpoint), empty state
- [X] T010 [US1] Wire `<MyInvitations />` into `apps/web/src/features/settings/AccountSettings.tsx`
- [X] T011 [P] [US1] i18n keys (en-US/pt-BR) for My Invitations
- [X] T012 [US1] Vitest: `apps/web/tests/members/MyInvitations.test.tsx`

## Phase 4: User Story 2 — Invite by email (P2)

- [X] T013 [P] [US2] Implement `lookup_invitee_by_email(db, actor_id, project_id, email)` application service in `apps/api/src/agenith/memberships/application/lookup_invitee_by_email.py`, reusing the exact `Capability.PROPOSE_INVITATION` check
- [X] T014 [US2] Add `GET /projects/{project_id}/invitations/lookup` route to `apps/api/src/agenith/memberships/api/router.py`
- [X] T015 [P] [US2] Contract tests in `apps/api/tests/memberships/test_invitee_lookup.py`: match found; no match → 404; caller without PROPOSE_INVITATION → 404
- [X] T016 [P] [US2] Add `lookupInviteeByEmail(projectId, email)` to `apps/web/src/features/members/api/membersClient.ts`
- [X] T017 [US2] Change `AccessGovernance.tsx`'s invite form to accept an email, call lookup then `proposeProjectInvitation` with the resolved id; surface "no account found" on 404
- [X] T018 [P] [US2] i18n keys for email-based invite + not-found error
- [X] T019 [US2] Vitest: extend `apps/web/tests/members/*` (or new file) covering resolved-id success and not-found error

## Phase 5: User Story 3 — Archived project visibility + restore (P2)

- [X] T020 [P] [US3] Wire `include_archived` param through `ListWorkspaceProjects`/`list_visible_in_workspace` call chain (repository already supports it) and add `include_archived: bool = False` query param to `GET /workspaces/{workspace_id}/projects`
- [X] T021 [P] [US3] Add `archived_at` to `ProjectResponse` in `apps/api/src/agenith/projects/api/router.py`
- [X] T022 [US3] Implement `RestoreProject` service in `apps/api/src/agenith/projects/application/restore_project.py` (mirrors `ArchiveProject`)
- [X] T023 [US3] Add `POST /projects/{project_id}/unarchive` route, `PROJECT_MANAGER`-gated identically to archive, writing `PROJECT_RESTORED` audit event
- [X] T024 [P] [US3] Contract tests in `apps/api/tests/projects/test_archive_restore.py`: archive is now audited; restore succeeds for PM and is audited; restore forbidden for non-PM; `include_archived=true` returns archived projects, default excludes them
- [X] T025 [P] [US3] Add `restoreProject(projectId)` and `include_archived` support to `apps/web/src/features/settings/api/settingsClient.ts`
- [X] T026 [US3] Add an "Archived projects" section with Restore action to `apps/web/src/features/settings/TenancyManagement.tsx`
- [X] T027 [P] [US3] i18n keys for archived section + restore
- [X] T028 [US3] Vitest: extend `apps/web/tests/settings/*` covering the archived list + restore

## Phase 6: User Story 4 — Reach Organization/Workspace without a Project (P3)

- [X] T029 [US4] In `apps/web/src/features/members/MembersList.tsx`, when `useTenancyContext()` status is not `'ready'`, render an Organization → Workspace picker (reusing `listOrganizations`/`listWorkspaces` from `settingsClient.ts`) and pass the selection into `OrganizationMembers`/`WorkspaceMembers` instead of the current dead empty-state-only branch
- [X] T030 [P] [US4] i18n keys for the fallback picker
- [X] T031 [US4] Vitest: `apps/web/tests/members/MembersList.test.tsx` — extend to cover the zero-Project fallback path reaching `OrganizationMembers`

## Phase 7: Polish

- [X] T032 [P] Update `specs/024-product-convergence/api-frontend-parity.md` — mark items 1 and 3 of "Confirmed missing product work" closed, referencing feature 027
- [X] T033 Run full backend gate: `ruff check src tests`, `mypy src`, full `pytest`
- [X] T034 Run full frontend gate: `npx vitest run`, `npm run build`, `tsc --noEmit`
- [X] T035 Execute quickstart.md manual scenarios

## Dependencies

Phase 2 → Phase 5 (archive audit must exist before restore's symmetric audit makes sense).
US1/US2/US3/US4 otherwise touch disjoint files, no cross-dependencies.

## Implementation strategy

1. Phase 1+2 (small, required for US3's audit symmetry).
2. US1 (P1) — closes the actual dead-end (missed invitations).
3. US2, US3 (P2) — UX/administration quality gaps.
4. US4 (P3) — narrowest fallback fix, ship last.
