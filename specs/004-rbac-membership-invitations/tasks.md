# Tasks: RBAC, Membership & Invitations

**Input**: Design documents from `/specs/004-rbac-membership-invitations/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/rbac-invitations-api.md](contracts/rbac-invitations-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 6 scenarios (fail-closed capability
check, approval gate integrity, last-owner guard, re-verification at acceptance, expiry supersedes
approval, revocation takes effect on next request). Not optional for this feature.

**Organization**: Tasks grouped by user story (US1–US5, per spec.md priorities P1/P1/P1/P2/P2) for
independent implementation/testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4/US5, or blank for Setup/Foundational/Polish

## Path Conventions

Extends the 003 monorepo modules in place (see plan.md Project Structure): role-assignment logic
added to `apps/api/src/agenith/{organizations,workspaces,projects}/{api,application,domain,infrastructure}/`;
invitation lifecycle, capability matrix, and audit trail added to
`apps/api/src/agenith/memberships/{api,application,domain,infrastructure}/`. Tests under
`apps/api/tests/{organizations,workspaces,projects,memberships}/`. No new top-level module.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: No new module skeletons needed (all 4 modules already exist from 003). No new
backend dependency (research.md Decision 6).

- [X] T001 Confirm `apps/api/src/agenith/{organizations,workspaces,projects,memberships}/` module skeletons from 003 are present and importable (sanity check only, no new files expected).

**Checkpoint**: Ready to extend existing modules.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema alterations/additions, the capability matrix, and the extended authorization
dependency chain every user story depends on. No user story can be implemented until this phase is
done.

**⚠️ CRITICAL**: Blocks all of Phase 3–7.

- [X] T002 Alter `OrganizationMembership` ORM model in `apps/api/src/agenith/organizations/infrastructure/models.py` — extend `role` enum from single-value `OWNER` to `OWNER`/`ADMIN`/`MEMBER` (data-model.md).
- [X] T003 Add `WorkspaceMembership` ORM model in `apps/api/src/agenith/workspaces/infrastructure/models.py` per data-model.md (role enum OWNER/ADMIN/MEMBER/VIEWER, unique on `(workspace_id, user_id)`).
- [X] T004 Alter `ProjectMembership` ORM model in `apps/api/src/agenith/projects/infrastructure/models.py` — add `role` enum (PROJECT_MANAGER/EDITOR/MEMBER/VIEWER) and `approver` boolean column (data-model.md) (depends on T003 for migration ordering, not code).
- [X] T005 Add `ProjectInvitation` ORM model in `apps/api/src/agenith/memberships/infrastructure/models.py` per data-model.md (state enum, partial unique index on `(project_id, invitee_user_id)` WHERE state='pending').
- [X] T006 Add `AuthorizationAuditEvent` ORM model in `apps/api/src/agenith/memberships/infrastructure/models.py` per data-model.md (separate from 002's `auth_audit_events`, research.md Decision 2).
- [X] T007 Generate the Alembic migration `apps/api/migrations/versions/<rev>_rbac_membership_invitations.py` — alters `OrganizationMembership.role` enum (existing rows keep OWNER), creates `WorkspaceMembership`, alters `ProjectMembership` (+role backfilled to PROJECT_MANAGER for existing rows per data-model.md's backfill note, +approver default false), creates `ProjectInvitation` + partial unique index, creates `AuthorizationAuditEvent` (depends on T002–T006).
- [X] T008 [P] Implement `apps/api/src/agenith/memberships/domain/capability_matrix.py` — static `(tenancy_level, role) → set[capability]` mapping per data-model.md's illustrative table; a `has_capability(level, role, capability) -> bool` function that returns `False` for any undefined combination (fail-closed default, research.md Decision 4).
- [X] T009 [P] Implement `apps/api/src/agenith/memberships/domain/invitation_state_machine.py` — framework-free state-transition validation for `ProjectInvitation` (pending→approved/rejected/canceled/expired, approved→accepted/canceled/expired), raising domain errors on invalid transitions (e.g., `InvitationNotPending`, `InvitationExpired`) (Constitution VII, no SQLAlchemy import).
- [X] T010 [P] Implement `apps/api/src/agenith/memberships/domain/errors.py` — domain error types used across role-assignment and invitation use cases (e.g., `LastOwnerRequired`, `CapabilityDenied`, `AlreadyMember`, `InvitationAlreadyPending`).
- [X] T011 Extend `apps/api/src/agenith/organizations/infrastructure/repository.py` — add `count_owners(organization_id)` (used by last-owner guard) and role-update methods (depends on T002).
- [X] T012 [P] Implement `apps/api/src/agenith/workspaces/infrastructure/repository.py` additions — `WorkspaceMembership` CRUD, `get_membership(workspace_id, user_id)` (depends on T003).
- [X] T013 [P] Extend `apps/api/src/agenith/projects/infrastructure/repository.py` — `ProjectMembership` role-update methods, `count_project_managers(project_id)` (depends on T004).
- [X] T014 Implement `apps/api/src/agenith/memberships/infrastructure/repository.py` additions — `ProjectInvitation` CRUD (`create`, `get_by_id`, `get_pending_for_pair`, `list_for_project`), `AuthorizationAuditEvent` CRUD (`record`, `list_visible_to_user`) (depends on T005, T006).
- [X] T015 Extend `apps/api/src/agenith/memberships/api/dependencies.py` — add capability-aware dependencies layered on 003's existing `require_organization_member`/`require_project_member`/`require_workspace_parent_org_member`: `require_capability(level, capability)` checking the caller's role via T008's matrix, fail-closed (depends on T008, T011, T012, T013).
- [X] T016 Implement `apps/api/src/agenith/memberships/application/record_audit_event.py` — shared helper called by every role-assignment and invitation-lifecycle use case below to write an `AuthorizationAuditEvent` row (FR-017) (depends on T014).

### Foundational tests

- [X] T017 [P] Unit tests for `capability_matrix.py` in `apps/api/tests/memberships/test_capability_matrix.py` — table-driven, asserting every named (level, role, capability) combination from data-model.md, and asserting an undefined combination returns `False` (fail-closed, CHK005/CHK006).
- [X] T018 [P] Unit tests for `invitation_state_machine.py` in `apps/api/tests/memberships/test_invitation_state_machine.py` — every valid transition succeeds, every invalid transition (e.g., approve an already-rejected invitation) raises the correct domain error.
- [X] T019 Migration test in `apps/api/tests/test_migrations.py` (extends 002/003's pattern) asserting: `OrganizationMembership.role` enum includes ADMIN/MEMBER, `WorkspaceMembership` table + unique index exist, `ProjectMembership` has `role`/`approver` with existing rows backfilled to PROJECT_MANAGER, `ProjectInvitation`'s partial unique index exists, `AuthorizationAuditEvent` exists; downgrade cleanly reverses (depends on T007).

**Checkpoint**: Foundation ready — schema migrated, capability matrix and state machine testable in
isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Organization owner assigns roles to members (Priority: P1) 🎯 MVP

**Goal**: Organization/Workspace role assignment with the last-owner guard (FR-001–FR-004).

**Independent Test**: An Organization owner changes another member's Organization role from MEMBER
to ADMIN; the change is persisted and immediately affects authorization.

### Tests for User Story 1 ⚠️

- [X] T020 [P] [US1] Integration test: Organization OWNER/ADMIN assigns a new Organization role to a member → 200, change persisted, audit event recorded — `apps/api/tests/organizations/test_assign_role.py`.
- [X] T021 [P] [US1] Integration test: Organization OWNER/ADMIN assigns a Workspace role to an Organization member, scoped to that Workspace only (does not alter roles in other Workspaces) — `apps/api/tests/workspaces/test_assign_role.py`.
- [X] T022 [P] [US1] Integration test (negative path): non-owner, non-admin member attempts a role change → 403, fail-closed — `apps/api/tests/organizations/test_assign_role.py`.
- [X] T023 [P] [US1] Integration test (negative path — last-owner guard): attempting to demote or remove the sole remaining Organization OWNER → 409 `last_owner_required`, nothing changed — `apps/api/tests/organizations/test_last_owner_guard.py`.
- [X] T024 [P] [US1] Integration test: an Organization with 2+ OWNERs allows demoting one of them (guard only triggers at exactly zero remaining) — `apps/api/tests/organizations/test_last_owner_guard.py`.
- [X] T024a [P] [US1] Integration test: PROJECT_MANAGER changes an existing Project member's role (e.g., promotes MEMBER to PROJECT_MANAGER) or `approver` flag directly, without an invitation cycle → 200, persisted, audit event recorded — `apps/api/tests/projects/test_assign_role.py`.
- [X] T024b [P] [US1] Integration test (negative path — approval gate integrity): direct Project role assignment only works on an existing `ProjectMembership` row; attempting to use it to grant a brand-new person Project access (no prior membership) → 404/422, confirming direct assignment cannot substitute for the invitation flow (FR-002's boundary with FR-005-013) — `apps/api/tests/projects/test_assign_role.py`.

### Implementation for User Story 1

- [X] T025 [US1] Implement `apps/api/src/agenith/organizations/application/assign_organization_role.py` — validates caller has role-assignment capability (T015), checks last-owner guard via `count_owners` (T011) before applying a demotion/removal, writes audit event (T016) (depends on T011, T015, T016).
- [X] T026 [US1] Implement `apps/api/src/agenith/workspaces/application/assign_workspace_role.py` — validates caller has role-assignment capability at Organization level (Workspace roles are Organization-owner/admin-assignable per FR-002), creates or updates `WorkspaceMembership`, writes audit event (depends on T012, T015, T016).
- [X] T026a [US1] Implement `apps/api/src/agenith/projects/application/assign_project_role.py` — validates caller is PROJECT_MANAGER (T015), requires target `user_id` to already have a `ProjectMembership` row (rejects if not — direct assignment never creates initial Project access, FR-002), updates `role`/`approver` on the existing row, writes audit event (depends on T013, T015, T016).
- [X] T027 [US1] Add `PATCH /organizations/{id}/members/{user_id}`, `PATCH /workspaces/{id}/members/{user_id}`, and `PATCH /projects/{id}/members/{user_id}` routes per contracts/rbac-invitations-api.md, wired to T025/T026/T026a (depends on T025, T026, T026a).

**Checkpoint**: User Story 1 independently functional — role assignment + last-owner guard complete
and tested.

---

## Phase 4: User Story 2 - Member proposes a project invitation (Priority: P1) 🎯 MVP

**Goal**: Invitation proposal with duplicate/already-member rejection (FR-005, FR-006).

**Independent Test**: A Project member with invite capability submits an invitation; it's created
pending; the invitee has no access as a result of this action alone.

### Tests for User Story 2 ⚠️

- [X] T028 [P] [US2] Integration test: Project member with invite capability (EDITOR/MEMBER per matrix) proposes an invitation → 201, pending state, invitee has no access — `apps/api/tests/memberships/test_propose_invitation.py`.
- [X] T029 [P] [US2] Integration test (negative path): Project VIEWER (no invite capability) attempts to propose → 403 — `apps/api/tests/memberships/test_propose_invitation.py`.
- [X] T030 [P] [US2] Integration test (negative path): target user already a Project member → 409 `already_member` — `apps/api/tests/memberships/test_propose_invitation.py`.
- [X] T031 [P] [US2] Integration test (negative path): a pending invitation already exists for the same user/Project pair → 409 `invitation_already_pending`, verified against the DB-level partial unique index (not just an application-layer check) — `apps/api/tests/memberships/test_propose_invitation.py`.

### Implementation for User Story 2

- [X] T032 [US2] Implement `apps/api/src/agenith/memberships/application/propose_invitation.py` — validates caller's invite capability (T015), checks target not already a member and no existing pending invitation (T014), creates `ProjectInvitation` with `expires_at` = now + configured window, writes audit event (`invitation_proposed`) (depends on T014, T015, T016).
- [X] T033 [US2] Add `POST /projects/{id}/invitations` route per contracts/rbac-invitations-api.md, wired to T032 (depends on T032).

**Checkpoint**: User Stories 1 AND 2 independently functional.

---

## Phase 5: User Story 3 - Project Manager approves or rejects an invitation (Priority: P1) 🎯 MVP

**Goal**: PM-only approve/reject, rejection is terminal (FR-007–FR-010).

**Independent Test**: A Project Manager approves one pending invitation and rejects another; the
approved one becomes acceptable, the rejected one is permanently closed.

### Tests for User Story 3 ⚠️

- [X] T034 [P] [US3] Integration test: PROJECT_MANAGER approves a pending invitation → 200, state `approved`, notification triggered, no Workspace/Project membership created yet (FR-010 atomicity) — `apps/api/tests/memberships/test_approve_reject_invitation.py`.
- [X] T035 [P] [US3] Integration test: PROJECT_MANAGER rejects a pending invitation → 200, state `rejected`, subsequent approve attempt → 409 `invitation_not_pending` (terminal) — `apps/api/tests/memberships/test_approve_reject_invitation.py`.
- [X] T036 [P] [US3] Integration test (negative path — approval gate integrity): a non-PROJECT_MANAGER Project member (including one with `approver` flag set, per data-model.md's FR-008 scope note) attempts to approve/reject → 403 — `apps/api/tests/memberships/test_approve_reject_invitation.py`.
- [X] T037 [P] [US3] Integration test: a Project with 2 PROJECT_MANAGERs — either one's approve/reject decision is accepted and final — `apps/api/tests/memberships/test_approve_reject_invitation.py`.

### Implementation for User Story 3

- [X] T038 [US3] Implement `apps/api/src/agenith/memberships/application/approve_invitation.py` — validates caller is PROJECT_MANAGER (T015, role check only per FR-008/data-model.md scope note — not the `approver` flag), validates state via T009's state machine (pending + non-expired), transitions to `approved`, sends notification via `NotificationPort` (reused from 002), writes audit event (depends on T009, T014, T015, T016).
- [X] T039 [US3] Implement `apps/api/src/agenith/memberships/application/reject_invitation.py` — same authorization, transitions to `rejected` (terminal), writes audit event (depends on T009, T014, T015, T016).
- [X] T040 [US3] Add `POST /projects/{id}/invitations/{invitation_id}/approve` and `POST /projects/{id}/invitations/{invitation_id}/reject` routes per contracts/rbac-invitations-api.md, wired to T038/T039 (depends on T038, T039).

**Checkpoint**: User Stories 1, 2 AND 3 independently functional — the core human-in-the-loop
approval gate (Constitution III) is complete and tested. MVP reached.

---

## Phase 6: User Story 4 - Invitee accepts an approved invitation (Priority: P2)

**Goal**: Atomic acceptance creating minimum Workspace association + Project membership, with
re-verification (FR-011–FR-013).

**Independent Test**: An invitee with no prior Workspace relationship accepts an approved
invitation; gains exactly the minimum Workspace association plus the granted Project role.

### Tests for User Story 4 ⚠️

- [X] T041 [P] [US4] Integration test: invitee with no existing Workspace association accepts an approved invitation → 200, `WorkspaceMembership` (role VIEWER) + `ProjectMembership` (approved role) created atomically, invitee can now access the Project — `apps/api/tests/memberships/test_accept_invitation.py`.
- [X] T042 [P] [US4] Integration test: invitee who already has a Workspace association (e.g., existing VIEWER) accepts → existing `WorkspaceMembership` unchanged (not duplicated/downgraded), only `ProjectMembership` added — `apps/api/tests/memberships/test_accept_invitation.py`.
- [X] T043 [P] [US4] Integration test (negative path): invitee attempts to accept a still-`pending` (not yet approved) invitation → 409 `invitation_not_approved` — `apps/api/tests/memberships/test_accept_invitation.py`.
- [X] T044 [P] [US4] Integration test (negative path — expiry supersedes approval): an `approved` invitation aged past `expires_at` → accept attempt → 409 `invitation_expired` — `apps/api/tests/memberships/test_accept_invitation.py`.
- [X] T045 [P] [US4] Integration test (negative path — re-verification at acceptance): invitee's Organization membership was revoked after invitation was approved but before acceptance → 409 `membership_path_invalid`, no access granted (FR-013) — `apps/api/tests/memberships/test_accept_invitation.py`.
- [X] T046 [P] [US4] Integration test (negative path): a user other than the invitation's `invitee_user_id` attempts to accept it → 403 — `apps/api/tests/memberships/test_accept_invitation.py`.

### Implementation for User Story 4

- [X] T047 [US4] Implement `apps/api/src/agenith/memberships/application/accept_invitation.py` — validates caller is the invitee, validates state via T009 (approved + non-expired), re-verifies invitee's Organization membership (FR-013), calls `workspaces` repository (T012) to create `WorkspaceMembership` VIEWER if absent, creates `ProjectMembership` with approved role, all in one transaction; transitions invitation to `accepted`; writes audit event (research.md Decision 5 — memberships calls into workspaces's repository, doesn't own the write) (depends on T009, T012, T013, T014, T016).
- [X] T048 [US4] Add `POST /invitations/{invitation_id}/accept` route per contracts/rbac-invitations-api.md, wired to T047 (depends on T047).

**Checkpoint**: User Stories 1–4 independently functional — full invitation lifecycle from proposal
through granted access complete and tested.

---

## Phase 7: User Story 5 - Invitation expiry, cancellation and revoke (Priority: P2)

**Goal**: Cancel-before-decision, revoke-after-acceptance (FR-014–FR-016).

**Independent Test**: Let one invitation age past expiry and confirm it's un-actionable; cancel a
pending invitation and confirm it closes immediately; revoke an accepted membership and confirm
access is lost on the next request.

### Tests for User Story 5 ⚠️

- [X] T049 [P] [US5] Integration test (negative path): a `pending` invitation older than the expiry window → any approve/reject/accept attempt → treated as expired, rejected — `apps/api/tests/memberships/test_invitation_expiry.py`.
- [X] T050 [P] [US5] Integration test: original inviter cancels a still-pending invitation → 200 `canceled`, immediately closed, later approve attempt → 409 — `apps/api/tests/memberships/test_cancel_invitation.py`.
- [X] T051 [P] [US5] Integration test: PROJECT_MANAGER (not the original inviter) cancels a still-pending invitation → 200, same result (FR-015 allows either) — `apps/api/tests/memberships/test_cancel_invitation.py`.
- [X] T052 [P] [US5] Integration test (negative path): a user who is neither the inviter nor a PROJECT_MANAGER attempts to cancel → 403 — `apps/api/tests/memberships/test_cancel_invitation.py`.
- [X] T053 [P] [US5] Integration test (negative path — revocation takes effect on next request): PROJECT_MANAGER revokes an accepted `ProjectMembership` → 200; subsequent request by the affected user → 404, consistent with 003's revocation guarantee — `apps/api/tests/memberships/test_revoke_membership.py`.

### Implementation for User Story 5

- [X] T054 [US5] Implement `apps/api/src/agenith/memberships/application/cancel_invitation.py` — validates caller is inviter or PROJECT_MANAGER (T015), validates state via T009 (must be pending or approved, not yet accepted), transitions to `canceled`, writes audit event (depends on T009, T014, T015, T016).
- [X] T055 [US5] Implement `apps/api/src/agenith/memberships/application/revoke_membership.py` — validates caller is PROJECT_MANAGER, deletes/deactivates the target `ProjectMembership` row, writes audit event (`membership_revoked`) (depends on T013, T015, T016).
- [X] T056 [US5] Add `POST /projects/{id}/invitations/{invitation_id}/cancel` and `POST /projects/{id}/members/{user_id}/revoke` routes per contracts/rbac-invitations-api.md, wired to T054/T055 (depends on T054, T055).
- [X] T057 [US5] Add `GET /projects/{id}/invitations` and `GET /authorization-audit-events` routes per contracts/rbac-invitations-api.md — list endpoints scoped server-side to the caller's tenancy access, not client-filtered (FR-017, FR-019) (depends on T014, T015).

**Checkpoint**: All 5 user stories independently functional — full RBAC + invitation lifecycle
complete and tested.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories.

- [X] T058 Run `ruff check` and `mypy` across the extended modules, fix findings.
- [x] T059 Run quickstart.md validation end-to-end against `make dev-up` (all 7 scenario groups).
      Automated as `scripts/validate/check_004_rbac.py`; 25 checks pass against a live stack.
      The run found three defects, all fixed with regression tests: acceptance could never
      succeed because it demanded an OrganizationMembership nothing could create (FR-013,
      rewritten); the audit listing required an `organization_id` the contract never mentioned;
      and invitation-lifecycle events stored only `project_id`, so the FR-017 trail was written
      but unreadable through the only endpoint that reads it.
- [X] T060 [P] Verify FR-019 non-enumeration: sweep all new endpoints for any response that would distinguish "exists but unauthorized" from "does not exist" outside the intentionally-403 capability-denial cases documented in contracts/rbac-invitations-api.md.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories (schema + capability
  matrix + extended authorization dependency chain every story's routes call).
- **User Stories (Phase 3–7)**: All depend on Foundational completion.
  - US1 (Phase 3) has no dependency on other stories — direct role assignment is independent of
    the invitation flow entirely (spec FR-002 note).
  - US2 (Phase 4) needs US1's capability-matrix wiring (Foundational, not US1's endpoints) to be
    testable — a Project member's invite capability is a Foundational concern, so US2 is
    implementable right after Foundational without waiting on US1's routes.
  - US3 (Phase 5) depends on US2 existing (there must be a pending invitation to approve/reject).
  - US4 (Phase 6) depends on US3 (needs an approved invitation to accept).
  - US5 (Phase 7) depends on US2 (cancel needs a pending/approved invitation) and US4 (revoke needs
    an accepted membership) — sequenced last.
- **Polish (Phase 8)**: Depends on all 5 user stories being complete.

### Within Each User Story

- Tests MUST be written and FAIL before implementation.
- Domain/repository (Foundational) before application services.
- Application services before routes.
- Story complete before moving to next priority.

### Parallel opportunities

- Foundational domain tasks (T008–T010) run in parallel; repository tasks (T011–T013) run in
  parallel with each other after T007 lands.
- All [P]-marked test tasks within a user story phase run in parallel.
- US1 and US2 can be staffed in parallel once Foundational is done (US2 only needs the capability
  matrix, not US1's role-assignment endpoints).

---

## Implementation Strategy

### MVP First (User Stories 1 + 2 + 3)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories).
3. Complete Phase 3: User Story 1 (role assignment).
4. Complete Phase 4: User Story 2 (propose invitation).
5. Complete Phase 5: User Story 3 (approve/reject) — together these three stories deliver the
   complete human-in-the-loop approval gate (Constitution III), the feature's core value, even
   before acceptance/revoke exist.
6. **STOP and VALIDATE**: quickstart.md scenarios 1–3 pass independently.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → test independently (roles assignable, last-owner guard holds).
3. US2 → test independently (invitations proposable, duplicates rejected).
4. US3 → test independently (approval gate enforced) — MVP reached.
5. US4 → test independently (acceptance grants access correctly).
6. US5 → test independently (expiry/cancel/revoke close the lifecycle) — full feature complete.
