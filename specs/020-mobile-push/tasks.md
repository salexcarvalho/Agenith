# Tasks: Mobile Push

**Input**: Design documents from `/specs/020-mobile-push/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/mobile-push-api.md](contracts/mobile-push-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 9 scenarios (adapter isolation,
push-failure-doesn't-affect-other-channels, invalid-token-invalidates-registration,
revoked-device-receives-nothing, tenant/access isolation, preference incl. Project-scoping,
security-sensitive-cannot-be-disabled, deep-link resolution, multi-device fan-out). Not optional.

**Organization**: Tasks grouped by user story (US1–US3, per spec.md priorities, all P1).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3, or blank for Setup/Foundational/Polish

## Path Conventions

Extends `apps/api/src/agenith/notifications/` (017) and `apps/mobile/src/` (018/019). Backend
tests in `apps/api/tests/notifications/`; mobile tests in `apps/mobile/__tests__/notifications/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New backend files and mobile source directories within the existing modules.

- [ ] T001 [P] Create backend file scaffolds `apps/api/src/agenith/notifications/{push_port.py,apprise_push_adapter.py}`.
- [ ] T002 [P] Create mobile source directory scaffold `apps/mobile/src/notifications/`.
- [ ] T003 [P] Create test directory scaffolds `apps/api/tests/notifications/` (extend existing) and `apps/mobile/__tests__/notifications/`.

**Checkpoint**: Directory/file structure exists.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, port interface, and adapter every user story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–5.

- [ ] T004 Implement `DeviceRegistration` entity in `apps/api/src/agenith/notifications/domain/entities.py` (extends 017's file) (data-model.md).
- [ ] T005 Extend `NotificationDelivery.channel` enum with `push` and add nullable `device_registration_id` FK in `apps/api/src/agenith/notifications/domain/entities.py` and `infrastructure/models.py` (data-model.md).
- [ ] T006 Extend `NotificationPreference` with `project_id` (nullable) and `applies_to_push` in `apps/api/src/agenith/notifications/domain/entities.py` and `infrastructure/models.py` (data-model.md).
- [ ] T007 Write Alembic migration `apps/api/migrations/versions/<rev>_mobile_push_tables.py` for T004-T006 (Constitution X).
- [ ] T008 [P] Implement `PushNotificationPort` interface in `apps/api/src/agenith/notifications/push_port.py` (FR-004, depends on T001).
- [ ] T009 [P] Implement `apprise_push_adapter.py` — Apprise-based adapter implementing `PushNotificationPort`, FCM target for both platforms (FR-005, FR-005a, depends on T008).
- [ ] T010 Implement `apps/api/src/agenith/notifications/infrastructure/repository.py` additions — `DeviceRegistration` CRUD (depends on T004, T007).

### Foundational tests

- [ ] T011 [P] Code-structure test confirming no FCM/APNs-specific symbol or import appears outside `apprise_push_adapter.py` (FR-004, FR-005, SC-001) — `apps/api/tests/notifications/test_adapter_isolation.py`.
- [ ] T012 [P] Unit test confirming a mock adapter satisfying `PushNotificationPort` can be substituted with zero changes to calling code (FR-004a, CHK002) — `apps/api/tests/notifications/test_push_port_contract.py`.

**Checkpoint**: Foundation ready — data model, port, and adapter testable in isolation, user story
implementation can begin.

---

## Phase 3: User Story 1 - Mobile device registers to receive push notifications (Priority: P1) 🎯 MVP

**Goal**: Device registration/revocation endpoints and mobile-side registration flow (FR-001–FR-003).

**Independent Test**: Grant push permission on a test device, confirm `DeviceRegistration` created;
sign out, confirm revoked.

### Tests for User Story 1 ⚠️

- [ ] T013 [P] [US1] Test: device registration creates `DeviceRegistration` with `status: active` (FR-001) — `apps/api/tests/notifications/test_register_device.py`.
- [ ] T014 [P] [US1] Test: re-registering the same `(user_id, push_token)` refreshes rather than duplicates (FR-001, CHK006) — `apps/api/tests/notifications/test_register_device.py`.
- [ ] T015 [P] [US1] Test: sign-out revokes the device registration (FR-002) — `apps/api/tests/notifications/test_revoke_device.py`.
- [ ] T016 [P] [US1] Test: revoked device receives zero pushes for subsequent events (FR-002, SC-002) — `apps/api/tests/notifications/test_revoke_device.py`.
- [ ] T017 [P] [US1] Test: two devices for the same user are tracked independently (FR-003, User Story 1 scenario 4) — `apps/api/tests/notifications/test_register_device.py`.

### Implementation for User Story 1

- [ ] T018 [US1] Implement `apps/api/src/agenith/notifications/application/register_device.py` (depends on T010).
- [ ] T019 [US1] Implement `apps/api/src/agenith/notifications/application/revoke_device.py` (depends on T010).
- [ ] T020 [US1] Implement `POST /api/notifications/devices` and `DELETE /api/notifications/devices/{id}` routes in `apps/api/src/agenith/notifications/api/` (contracts/mobile-push-api.md, depends on T018, T019).
- [ ] T021 [US1] Implement `apps/mobile/src/notifications/registerDevice.ts` — requests OS push permission, captures token via `expo-notifications`, calls the registration endpoint (depends on T020).
- [ ] T022 [US1] Implement `apps/mobile/src/notifications/api.ts` — calls device registration/revocation endpoints via 018's `client.ts` (depends on T020).
- [ ] T023 [US1] Wire sign-out flow (018's existing auth screens) to call device revocation (FR-002) (depends on T022).

**Checkpoint**: Device registration/revocation independently functional and testable.

---

## Phase 4: User Story 2 - User receives a push notification for a relevant event (Priority: P1)

**Goal**: Push send path, preferences (incl. Project-scoping), deep links (FR-006, FR-004a, FR-010–FR-012).

**Independent Test**: Trigger a notification-worthy event for a user with a registered device;
confirm push sent via adapter and `NotificationDelivery` recorded.

### Tests for User Story 2 ⚠️

- [ ] T024 [P] [US2] Test: notification-worthy event with valid registration + push enabled sends via `PushNotificationPort`, alongside in-app notification (FR-006) — `apps/api/tests/notifications/test_send_push_notification.py`.
- [ ] T025 [P] [US2] Test: multi-device fan-out — one `NotificationDelivery` row per active device (FR-003, User Story 1 scenario 4, data-model.md fan-out) — `apps/api/tests/notifications/test_send_push_notification.py`.
- [ ] T026 [P] [US2] Test: push disabled for category → no push sent, in-app notification still created (FR-011) — `apps/api/tests/notifications/test_preferences.py`.
- [ ] T027 [P] [US2] Test: Project-scoped preference overrides category default for that Project's events (FR-011, CHK008) — `apps/api/tests/notifications/test_preferences.py`.
- [ ] T028 [P] [US2] Test: security-sensitive category cannot be disabled for push (FR-012, mirrors 017 FR-011) — `apps/api/tests/notifications/test_preferences.py`.
- [ ] T029 [P] [US2] Test: deep link payload resolves to correct entity/screen, not default landing (FR-010, SC-005) — `apps/mobile/__tests__/notifications/deepLink.test.ts`.

### Implementation for User Story 2

- [ ] T030 [US2] Implement `apps/api/src/agenith/notifications/application/send_push_notification.py` — resolves active registrations, sends via port, writes per-device `NotificationDelivery` (depends on T009, T010).
- [ ] T031 [US2] Wire `send_push_notification.py` into `create_notification.py`'s single entry point (017), synchronous call alongside `send_email_notification.py` (plan.md Constraints, depends on T030).
- [ ] T032 [US2] Extend `GET/PUT /api/notifications/preferences` routes for `push_enabled`/`project_id` (contracts/mobile-push-api.md, depends on T006).
- [ ] T033 [US2] Implement preference-resolution logic (Project-scoped overrides category default) in `apps/api/src/agenith/notifications/application/` (data-model.md Resolution order, depends on T032).
- [ ] T034 [US2] Implement `apps/mobile/src/notifications/deepLink.ts` — maps push payload to in-app navigation target (depends on T022).
- [ ] T035 [US2] Wire push-tap handling into mobile app entry (018's app/ structure) to invoke `deepLink.ts` (depends on T034).

**Checkpoint**: Push delivery, preferences, and deep links independently functional and testable,
layered on Phase 3's registration foundation.

---

## Phase 5: User Story 3 - Push delivery failure does not affect other delivery channels (Priority: P1)

**Goal**: Failure isolation and token invalidation (FR-007–FR-009).

**Independent Test**: Simulate push adapter failure; confirm in-app/email outcomes unaffected and
invalid-token failures invalidate the registration.

### Tests for User Story 3 ⚠️

- [ ] T036 [P] [US3] Test: simulated push failure leaves in-app `Notification` and email `NotificationDelivery` unaffected (FR-007, SC-003) — `apps/api/tests/notifications/test_failure_isolation.py`.
- [ ] T037 [P] [US3] Test: partial multi-device failure — one device fails, another succeeds, neither affects the other nor in-app/email (FR-007, CHK003) — `apps/api/tests/notifications/test_failure_isolation.py`.
- [ ] T038 [P] [US3] Test: invalid/expired-token failure marks `DeviceRegistration` as `status: invalid` (FR-008, SC-002) — `apps/api/tests/notifications/test_token_invalidation.py`.
- [ ] T039 [P] [US3] Test: subsequent send attempt skips an `invalid` registration, no retry (FR-008) — `apps/api/tests/notifications/test_token_invalidation.py`.
- [ ] T040 [P] [US3] Test: generic/transient adapter failure does NOT invalidate the registration (FR-008, CHK005) — `apps/api/tests/notifications/test_token_invalidation.py`.
- [ ] T041 [P] [US3] Test: push delivery outcome distinguishable from email/in-app, inspectable without credential exposure (FR-009) — `apps/api/tests/notifications/test_delivery_audit.py`.
- [ ] T042 [P] [US3] Test (negative path/tenant isolation): user without Project access receives zero push for that Project's events, including the event-to-send timing-gap case (FR-013, CHK007) — `apps/api/tests/notifications/test_tenant_isolation.py`.

### Implementation for User Story 3

- [ ] T043 [US3] Implement invalid-token detection and `DeviceRegistration` invalidation in `send_push_notification.py` (FR-008, depends on T030).
- [ ] T044 [US3] Implement send-time access re-check in `send_push_notification.py` (FR-013, CHK007, depends on T030).
- [ ] T045 [US3] Ensure `NotificationDelivery` write ordering isolates push from email/in-app per-channel, per-device (FR-007, FR-009, depends on T030, T005).

**Checkpoint**: Failure isolation and token lifecycle independently verified.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T046 [P] Mobile permission-request UI (i18n pt-BR/en-US, light/dark theme per 018's system).
- [ ] T047 [P] Backend audit-log review confirming no push token or credential appears in plaintext logs (Constitution XI, FR-009).
- [ ] T048 Full quickstart.md validation run (all 4 scenarios) against a local/simulated device with a mocked adapter.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, depends on Phase 3's device
  registrations existing) → Phase 5 (US3, depends on Phase 4's send path existing) → Phase 6
  (Polish).
- US1, US2, US3 are sequentially dependent here (unlike 019's parallel stories) — US2 needs
  registered devices from US1, US3 needs a send path from US2 to test failure against.

## Parallel Execution Examples

- Within Phase 2: T008-T009 (port + adapter, different files) in parallel; T011-T012 (tests) in
  parallel.
- Within Phase 3: T013-T017 (all test files) in parallel.
- Within Phase 4: T024-T029 (all test files) in parallel.
- Within Phase 5: T036-T042 (all test files) in parallel.

## Suggested MVP Scope

User Story 1 (Phase 3) alone: device registration/revocation is independently valuable and
testable, but delivers no actual push notifications yet. User Story 1 + User Story 2 (Phases 3-4)
together is the minimum for the backlog's core acceptance baseline ("push is adapter-based,"
"revoked devices stop receiving pushes" requires both). User Story 3 (Phase 5) hardens the
resilience guarantee and should not be deferred past initial release given Constitution XII's
auditability requirement.
