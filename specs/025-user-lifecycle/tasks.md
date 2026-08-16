---

description: "Task list for feature 025 — User Account Lifecycle"
---

# Tasks: User Account Lifecycle

**Input**: Design documents from `/specs/025-user-lifecycle/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/user-lifecycle-api.md, quickstart.md

**Tests**: Included — Constitution XVI mandates RBAC negative-path tests and quality gates before completion; this is a security/tenant-isolation-bearing feature.

**Organization**: Tasks are grouped by user story (US1-US4, per spec.md priorities) so each is independently implementable and testable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 (self-deactivation, P1) · US2 (ownership transfer, P1) · US3 (reactivation, P2) · US4 (deletion, P2)

## Phase 1: Setup

- [X] T001 Confirm `agenith-test-pg` disposable Postgres container is running and `apps/api/.venv` is active per quickstart.md prerequisites (no file changes — environment check only)

---

## Phase 2: Foundational (blocking prerequisites for ALL user stories)

**Purpose**: Schema, domain errors, and audit event vocabulary shared by every lifecycle action. No user story task may start before this phase is complete.

- [X] T002 Add `LifecycleState` enum (`active`/`inactive`/`deleted`) and `lifecycle_state`, `deactivated_by_user_id`, `lifecycle_changed_at` columns to `UserModel` in `apps/api/src/agenith/identity/infrastructure/models.py` (per data-model.md Entity changes)
- [X] T003 Create Alembic migration `apps/api/src/agenith/db/migrations/versions/00XX_user_lifecycle_state.py` adding the three columns with `lifecycle_state` defaulting to `active` for all existing rows (additive, no data loss) — follow the enum-migration pattern from research.md/prior migrations (`postgresql.ENUM(..., create_type=False)` after `DO $$ ... CREATE TYPE`)
- [X] T004 [P] Add `lifecycle_state`, `deactivated_by_user_id`, `lifecycle_changed_at` fields to the `User` dataclass in `apps/api/src/agenith/identity/domain/entities.py`
- [X] T005 [P] Add `LastActiveOwnerError`, `AccountAlreadyDeactivatedError`, `AccountNotInactiveError`, `AccountDeletedError`, `ConfirmationMismatchError`, `SelfTransferError` to `apps/api/src/agenith/identity/domain/errors.py` (identity-owned errors) and `apps/api/src/agenith/memberships/domain/errors.py` if that module has its own errors file — otherwise reuse the identity errors from the memberships layer for `LastActiveOwnerError`/`SelfTransferError`
- [X] T006 [P] Add `account_deactivated`, `account_reactivated`, `account_deletion_requested`, `account_deleted` to the `AuditEventType` literal in `apps/api/src/agenith/identity/infrastructure/audit.py`
- [X] T007 [P] Add `OWNERSHIP_TRANSFERRED = "ownership_transferred"` to `AuthorizationAuditEventType` in `apps/api/src/agenith/memberships/domain/entities.py`
- [X] T008 Add a row-locking last-active-OWNER count method `count_active_owners_for_update(organization_ids: list[UUID]) -> dict[UUID, int]` to the Organization membership repository (`apps/api/src/agenith/memberships/infrastructure/repository.py`), using `SELECT ... FOR UPDATE` on the relevant `organization_memberships` rows joined against `users.lifecycle_state = 'active'` (per research.md Decision 2) — this is the single shared guard every deactivation/deletion/transfer path calls
- [X] T009 Add `list_organizations_where_sole_active_owner(user_id: UUID) -> list[UUID]` to the same repository, used by every lifecycle action to build the `organization_ids` list in the `409 last_active_owner` error body

**Checkpoint**: Foundational phase complete once T002-T009 pass `ruff`/`mypy` and the migration applies cleanly (`alembic upgrade head` then `alembic downgrade -1` then `upgrade head` again) against the disposable Postgres.

---

## Phase 3: User Story 1 — Self-service account deactivation (P1)

**Goal**: A user can deactivate their own account, be signed out everywhere, and be blocked from logging back in — unless doing so would leave an Organization without an active OWNER.

**Independent Test**: Register a non-OWNER user, deactivate via API, confirm session termination and login rejection with a distinct error code; separately confirm a sole-OWNER user is blocked.

- [X] T010 [P] [US1] Contract test `test_deactivate_self_service` in `apps/api/tests/identity/test_account_lifecycle.py`: non-OWNER user deactivates → `204`, all sessions revoked, cookie cleared
- [X] T011 [P] [US1] Contract test `test_deactivate_blocked_login` in the same file: deactivated account login attempt → `401` with `account_deactivated` code, not `invalid_credentials`
- [X] T012 [P] [US1] Contract test `test_deactivate_last_owner_blocked` in the same file: sole OWNER deactivation attempt → `409` with `last_active_owner` and correct `organization_ids`
- [X] T013 [P] [US1] Contract test `test_deactivate_administrative` in the same file: Organization ADMIN deactivates another member via `POST /organizations/{id}/members/{user_id}/deactivate` → `204`; a MEMBER without `ASSIGN_ORG_ROLE` attempting the same → `403`; deactivating a non-member → `404`
- [X] T014 [US1] Implement `deactivate_account(actor_id, target_user_id, organization_id_for_admin_check=None)` application service in `apps/api/src/agenith/identity/application/deactivate_account.py`: checks `count_active_owners_for_update`/`list_organizations_where_sole_active_owner`, sets `lifecycle_state=inactive`, `deactivated_by_user_id`, `lifecycle_changed_at`, revokes all of the target's sessions (reuse existing `SessionRepository` revoke-all logic from `logout-all`), writes `account_deactivated` audit event
- [X] T015 [US1] Add `login` flow check in `apps/api/src/agenith/identity/api/router.py`: reject with `401 account_deactivated` before password verification succeeds if `user.lifecycle_state != "active"` (deleted accounts get the same generic code — do not leak deleted-vs-inactive distinction to an unauthenticated caller)
- [X] T016 [US1] Add `POST /auth/account/deactivate` route to `apps/api/src/agenith/identity/api/router.py` calling the self-service path of T014, clearing the session cookie on success (mirror existing logout route)
- [X] T017 [US1] Add `POST /organizations/{organization_id}/members/{user_id}/deactivate` route to `apps/api/src/agenith/memberships/api/router.py`, gated by `Capability.ASSIGN_ORG_ROLE` (mirror the existing `assign_organization_role_route` RBAC/404-vs-403 pattern), calling the administrative path of T014
- [X] T018 [US1] Add `deactivateAccount()` and `administrativeDeactivate(organizationId, userId)` to `apps/web/src/features/settings/api/settingsClient.ts` and `apps/web/src/features/members/api/membersClient.ts` respectively
- [X] T019 [US1] Build `apps/web/src/features/settings/AccountLifecycle.tsx`: deactivation section in Account Settings with a confirm dialog (single click, per research.md Decision 5 distinction from deletion) and a blocked-state message enumerating `organization_ids` when `409` is returned; add `en-US`/`pt-BR` i18n keys
- [X] T020 [US1] Add a "Deactivate" action + lifecycle-state badge to the Organization member list UI (`apps/web/src/features/members/` — same component that lists members from `GET /organizations/{id}/members`), calling `administrativeDeactivate`, visible only when the caller has `ASSIGN_ORG_ROLE`; i18n keys for both locales

**Checkpoint**: US1 fully functional and independently demoable — deactivate/login-block/last-owner-block all pass.

---

## Phase 4: User Story 2 — Ownership transfer (P1)

**Goal**: A sole Organization OWNER can transfer the OWNER role to another existing member, atomically, unblocking their own future deactivation/deletion.

**Independent Test**: Two-member Organization, OWNER transfers to the other member, confirm role swap and audit entry — independent of whether deactivation is exercised afterward.

- [X] T021 [P] [US2] Contract test `test_transfer_ownership_success` in `apps/api/tests/memberships/test_ownership_transfer.py`: OWNER transfers to existing member → `204`, roles swapped (new OWNER, old ADMIN), single `OWNERSHIP_TRANSFERRED` audit entry with both user ids
- [X] T022 [P] [US2] Contract test `test_transfer_ownership_non_member_rejected`: transfer to a `to_user_id` not a member of the Organization → `404`, no role change
- [X] T023 [P] [US2] Contract test `test_transfer_ownership_non_owner_forbidden`: caller who is ADMIN (not OWNER) attempts transfer → `403`
- [X] T024 [P] [US2] Contract test `test_transfer_ownership_self_rejected`: `to_user_id == actor_id` → `422 self_transfer`
- [X] T025 [P] [US2] Concurrency test `test_transfer_and_deactivate_race` in the same file: fire a deactivation and an ownership-transfer-away-from-self for the same sole OWNER concurrently (per quickstart.md Scenario 3) — assert the Organization always ends with ≥ 1 active OWNER regardless of interleaving, using the row-locking guard from T008
- [X] T026 [US2] Implement `transfer_ownership(actor_id, organization_id, to_user_id)` application service in `apps/api/src/agenith/memberships/application/transfer_ownership.py`: validates caller is current OWNER, `to_user_id` is an existing member, `to_user_id != actor_id`, swaps roles in one transaction using the row lock from T008, writes `OWNERSHIP_TRANSFERRED` audit event
- [X] T027 [US2] Add `POST /organizations/{organization_id}/ownership-transfer` route to `apps/api/src/agenith/memberships/api/router.py` per contracts/user-lifecycle-api.md
- [X] T028 [US2] Add `transferOwnership(organizationId, toUserId)` to `apps/web/src/features/members/api/membersClient.ts`
- [X] T029 [US2] Build `apps/web/src/features/members/OwnershipTransferDialog.tsx`: member picker (existing Organization members only), confirmation, error display for `404`/`422`; wire an "Transfer ownership" entry point visible to the current OWNER on the Organization member list; `en-US`/`pt-BR` i18n keys

**Checkpoint**: US2 independently demoable — transfer works standalone; combined with US1 the full "unblock and deactivate" journey works.

---

## Phase 5: User Story 3 — Reactivation (P2)

**Goal**: A self-deactivated account can be reactivated by its owner; an administratively-deactivated account can only be reactivated by an Organization ADMIN/OWNER.

**Independent Test**: Deactivate then reactivate an account, confirm login works again and prior roles are unchanged; separately confirm the self-vs-administrative reactivation boundary.

- [X] T030 [P] [US3] Contract test `test_reactivate_self_deactivated` in `apps/api/tests/identity/test_account_lifecycle.py`: self-deactivated account calls `POST /auth/account/reactivate` with its email → `204`, `lifecycle_state` back to `active`, login succeeds again, memberships/roles unchanged
- [X] T031 [P] [US3] Contract test `test_reactivate_administrative_blocks_self`: administratively-deactivated account calls self-reactivate → `204` response (anti-enumeration) but DB state remains `inactive` (per quickstart.md Scenario 5)
- [X] T032 [P] [US3] Contract test `test_reactivate_administrative_by_admin`: Organization ADMIN calls `POST /organizations/{id}/members/{user_id}/reactivate` on an administratively-deactivated member → `204`, `active` again
- [X] T033 [P] [US3] Contract test `test_reactivate_deleted_account_rejected`: reactivation attempt (self or administrative) on a `deleted` account → no state change (FR-009)
- [X] T034 [US3] Implement `reactivate_account(actor_id_or_none, target_email_or_user_id, is_administrative: bool)` application service in `apps/api/src/agenith/identity/application/reactivate_account.py`: enforces FR-007/FR-008 eligibility (`deactivated_by_user_id == target.id` for self-service; administrative requires actor capability), no-ops silently (still audits nothing) when ineligible, writes `account_reactivated` audit event only on an actual transition
- [X] T035 [US3] Add `get_reactivation_rate_limiter()` to `apps/api/src/agenith/identity/api/dependencies.py` (`auth:reactivation_attempts` key prefix, mirroring `get_reset_request_rate_limiter`)
- [X] T036 [US3] Add `POST /auth/account/reactivate` route (unauthenticated, rate-limited, anti-enumeration generic `204`) to `apps/api/src/agenith/identity/api/router.py`
- [X] T037 [US3] Add `POST /organizations/{organization_id}/members/{user_id}/reactivate` route to `apps/api/src/agenith/memberships/api/router.py`, gated by `Capability.ASSIGN_ORG_ROLE`
- [X] T038 [US3] Add `reactivateAccount(email)` to `apps/web/src/auth/api/authClient.ts` and a reactivation entry point on the login page (shown after an `account_deactivated` login error) plus a "Reactivate" action on the Organization member list for administrative reactivation; `en-US`/`pt-BR` i18n keys

**Checkpoint**: US3 independently demoable — full deactivate→reactivate round trip and the self-vs-administrative boundary both verified.

---

## Phase 6: User Story 4 — Permanent deletion with anonymization (P2)

**Goal**: A user can permanently and irreversibly delete their own account; personal data is anonymized while historical content and its authorship remain intact.

**Independent Test**: Delete a deactivated test account, confirm anonymized display label on its historical content and permanent login rejection.

- [X] T039 [P] [US4] Contract test `test_delete_self_service` in `apps/api/tests/identity/test_account_lifecycle.py`: correct confirmation → `204`, `lifecycle_state=deleted`, email/password_hash overwritten, `UserProfile.display_name`/avatar cleared, sessions revoked
- [X] T040 [P] [US4] Contract test `test_delete_confirmation_mismatch`: wrong confirmation string → `422 confirmation_mismatch`, no state change
- [X] T041 [P] [US4] Contract test `test_delete_last_owner_blocked`: sole OWNER deletion attempt → `409 last_active_owner`
- [X] T042 [P] [US4] Contract test `test_delete_preserves_referential_integrity`: deleted user's authored Task/comment (feature 007) still resolves and renders the anonymized display name to another member, record ids unchanged
- [X] T043 [P] [US4] Contract test `test_delete_audit_before_anonymization`: assert an `account_deletion_requested` audit event exists with the pre-anonymization actor reference, followed by `account_deleted`, per FR-012 ordering
- [X] T044 [P] [US4] Contract test `test_delete_no_administrative_endpoint`: confirm no route exists allowing an Organization ADMIN/OWNER to delete another user's account (Clarification Q1) — assert `404`/`405` on any attempted administrative-delete path, or grep-based structural test if no such route was ever added
- [X] T045 [US4] Implement `delete_account(actor_id, confirmation)` application service in `apps/api/src/agenith/identity/application/delete_account.py`: validates `confirmation == "DELETE"`, runs the last-active-owner guard, writes `account_deletion_requested` audit event, overwrites `email`/`password_hash` per research.md Decision 4, clears `UserProfile` fields, revokes sessions, sets `lifecycle_state=deleted`, `deactivated_by_user_id=None`, writes `account_deleted` audit event
- [X] T046 [US4] Add `POST /auth/account/delete` route to `apps/api/src/agenith/identity/api/router.py` per contracts/user-lifecycle-api.md
- [X] T047 [US4] Add `deleteAccount(confirmation)` to `apps/web/src/features/settings/api/settingsClient.ts`
- [X] T048 [US4] Add a permanent-deletion section to `apps/web/src/features/settings/AccountLifecycle.tsx`: typed-confirmation ("DELETE") dialog distinct from the deactivation dialog (research.md Decision 5), blocked-state message for `409`, success redirects to a signed-out state; `en-US`/`pt-BR` i18n keys

**Checkpoint**: US4 independently demoable — full deletion flow with anonymization and referential-integrity verification.

---

## Phase 7: Polish & Cross-Cutting

- [X] T049 [P] Add `lifecycle_state`/`lifecycle_changed_at` fields to the `GET /organizations/{organization_id}/members` response serializer in `apps/api/src/agenith/memberships/api/router.py` (additive, per contracts/user-lifecycle-api.md) and render a lifecycle-state badge in the existing member list UI (SC-005)
- [X] T050 [P] Update `specs/024-product-convergence/api-frontend-parity.md` gap 6 entry to reference feature 025 as closing it, once T002-T048 are verified
- [X] T051 Run full backend gate: `ruff check src tests`, `mypy src`, full `pytest` suite (not just this feature's tests — confirm no regression in `identity`/`memberships` suites)
- [X] T052 Run full frontend gate: `npx vitest run`, `npm run build`, `tsc` typecheck in `apps/web`
- [X] T053 Execute quickstart.md Scenarios 1-5 end-to-end against the disposable Postgres and record results (this is the manual/integration verification step, distinct from the unit/contract tests above)

---

## Dependencies

- **Phase 1 (Setup)** → **Phase 2 (Foundational)** → all user story phases.
- **US1 (P1)** and **US2 (P1)** have no dependency on each other but both depend on Phase 2 (T008/T009 guard is shared). US1 can ship alone (deactivation without transfer just means sole-OWNER users stay blocked, which is correct behavior, not a bug).
- **US3 (P2)** depends on US1 (reactivation only makes sense once deactivation exists) — do not start Phase 5 before Phase 3 is checkpointed.
- **US4 (P2)** depends on Phase 2 only (T008/T009 guard) but reuses the same `AccountLifecycle.tsx` file as US1 (T019/T048 touch the same component) — sequence US4's frontend task after US1's to avoid merge conflicts, backend (T039-T046) can proceed in parallel with US2/US3.
- **Phase 7 (Polish)** depends on all four user stories being checkpointed.

## Parallel execution examples

Within Phase 2 (after T002/T003 land): T004, T005, T006, T007 can run in parallel (different files).

Within Phase 3: T010-T013 (all in one new test file, but independent test functions) can be drafted in parallel by one engineer; T014 must land before T016/T017 can be verified end-to-end.

Across phases: once Phase 2 is checkpointed, US1 (Phase 3) and US2 (Phase 4) backend tasks (T014/T026) can proceed in parallel since they touch different application-service files and different router files (`identity/api/router.py` vs `memberships/api/router.py`), converging only at T017 (which calls into US1's T014, not US2).

## Implementation strategy — MVP first

1. Phase 1 + Phase 2 (foundational) — required regardless of scope.
2. **MVP = US1 only**: self-deactivation with last-owner protection already closes the most-cited audit gap (parity audit gap 6) and is demoable/shippable alone — sole-OWNER users simply stay blocked until US2 ships.
3. Add US2 next — unblocks the sole-OWNER case end-to-end.
4. Add US3 — makes deactivation reversible (safe to use in production without support-ticket-only recovery).
5. Add US4 last — highest risk, fully independent of US3 once Phase 2's guard exists, but ship after US1-3 are stable since it reuses US1's frontend component.
