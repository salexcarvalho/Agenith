# Tasks: Notification Center & Email

**Input**: Design documents from `/specs/017-notification-center-email/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/notifications-api.md](contracts/notifications-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 8 scenarios (notification creation
independent of email outcome, no-secrets-in-payload, security-sensitive delivery cannot be
disabled, exactly-once notification per overlapping relevance, localized template fallback, content
snapshot independence, preference default safety, tenant/user isolation). Not optional.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P1/P1/P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

Extends the existing `apps/api/src/agenith/notifications/{api,application,domain,infrastructure}/`
module (001). Tests in `apps/api/tests/notifications/`. One new frontend feature directory:
`apps/web/src/features/notifications/`. `port.py`/`smtp_adapter.py` remain unmodified.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New subdirectories within the existing module.

- [X] T001 [P] Create `apps/api/src/agenith/notifications/{api,application,domain,infrastructure}/__init__.py` if not already present (module already has `port.py`/`smtp_adapter.py` at top level; subdirectories are new).
- [X] T002 [P] Create test directory `apps/api/tests/notifications/__init__.py`.
- [X] T003 [P] Create frontend feature directory `apps/web/src/features/notifications/` with `i18n/messages.ts` scaffold.

**Checkpoint**: Module subdirectories exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, template registry, and the centralized notification entry point every user
story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [X] T004 Define SQLAlchemy ORM models for `Notification`, `NotificationDelivery`, `NotificationPreference` in `apps/api/src/agenith/notifications/infrastructure/models.py` per data-model.md.
- [X] T005 Generate the Alembic migration `apps/api/migrations/versions/<rev>_notifications_tables.py` creating all 3 tables from T004 (depends on T004).
- [X] T006 [P] Implement `apps/api/src/agenith/notifications/domain/templates.py` — code-defined (event_type, language) → template registry, pt-BR/en-US, fallback-to-default logic (FR-005, FR-016, research.md Decision 3).
- [X] T007 [P] Implement `apps/api/src/agenith/notifications/domain/entities.py` (dataclasses) and `errors.py` (`CategoryNotConfigurable`), framework-free.
- [X] T008 Implement `apps/api/src/agenith/notifications/infrastructure/repository.py` — CRUD for all 3 entities, `has_existing_notification(user_id, event_type, dedup_key)` supporting FR-013 (depends on T004).
- [X] T009 Implement `apps/api/src/agenith/notifications/application/create_notification.py` — the single entry point (research.md Decision 2), enforces exactly-once via T008's dedup check, writes `Notification` unconditionally, then attempts `send_email_notification.py` (T010) and records `NotificationDelivery` regardless of outcome (FR-007) (depends on T008).
- [X] T010 Implement `apps/api/src/agenith/notifications/application/send_email_notification.py` — checks security-sensitive-category bypass (FR-011, no preference lookup for these) vs. standard preference lookup, renders via T006, calls the EXISTING `NotificationPort.send_email` (no modification to `port.py`/`smtp_adapter.py`) (depends on T006, T008).

### Foundational tests

- [X] T011 [P] Unit tests for `templates.py` in `apps/api/tests/notifications/test_templates.py` — every event type has pt-BR/en-US content, missing-language fallback works (FR-005, FR-016).
- [X] T012 [P] Unit tests scanning every rendered template for long-lived-secret substrings (passwords, API key patterns), confirming single-use reset tokens are NOT flagged (FR-006's clarified scope, SC-002, CHK002) — `apps/api/tests/notifications/test_no_secrets.py`.
- [X] T013 Migration test in `apps/api/tests/test_migrations.py` (extends 002-016's pattern) asserting all 3 tables exist with correct constraints, downgrade cleanly reverses (depends on T005).

**Checkpoint**: Foundation ready — templates, centralized entry point, and delivery-independence
ordering testable in isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - User receives an in-app notification for a relevant event (Priority: P1) 🎯 MVP

**Goal**: In-app notification creation, inbox, read state, correct targeting (FR-001–FR-003,
FR-013–FR-014).

**Independent Test**: Trigger a notification-worthy event, confirm target user's inbox shows it
unread; confirm uninvolved users don't see it.

### Tests for User Story 1 ⚠️

- [X] T014 [P] [US1] Integration test: 013 approval-eligibility event → `Notification` created, unread (FR-001, FR-002) — `apps/api/tests/notifications/test_create_notification.py`.
- [X] T015 [P] [US1] Integration test: mark read → `read: true`, `read_at` populated (FR-002) — `apps/api/tests/notifications/test_inbox.py`.
- [X] T016 [P] [US1] Integration test (negative path): uninvolved user's inbox does not show another user's notification (FR-003, FR-017) — `apps/api/tests/notifications/test_tenant_isolation.py`.
- [X] T017 [P] [US1] Integration test: overlapping relevance (Project member + approval-eligible) → exactly one notification (FR-013, SC-004) — `apps/api/tests/notifications/test_dedup.py`.
- [X] T018 [P] [US1] Integration test: notification referencing a later-archived Idea remains fully readable (FR-014) — `apps/api/tests/notifications/test_content_snapshot.py`.

### Implementation for User Story 1

- [X] T019 [US1] Implement `apps/api/src/agenith/notifications/application/mark_read.py` (depends on T008).
- [X] T020 [US1] Implement API routes (GET inbox, POST mark-read) in `apps/api/src/agenith/notifications/api/routes.py`, wired to `get_current_session`, scoped to requester's own data (depends on T019, T009).
- [X] T021 [US1] Wire 003/004/013's relevant event points to call `create_notification.py` (T009) — e.g., 013's `decide_request.py`/`create_grant`-adjacent flows, 004's invitation lifecycle (depends on T009).
- [X] T022 [P] [US1] Implement `apps/web/src/features/notifications/NotificationInbox.tsx`.

**Checkpoint**: In-app notification creation and inbox independently functional and testable.

---

## Phase 4: User Story 2 - User receives email delivery for security-sensitive and collaboration events (Priority: P1)

**Goal**: Localized email delivery, no-secrets guarantee (FR-004–FR-006).

**Independent Test**: Trigger a security-sensitive event, confirm localized email sent with no
secret content.

### Tests for User Story 2 ⚠️

- [X] T023 [P] [US2] Integration test: security-sensitive event → email sent via `NotificationPort`, content matches recipient's language (FR-004, FR-005) — `apps/api/tests/notifications/test_email_delivery.py`.
- [X] T024 [P] [US2] Integration test: recipient with no language preference → default-language template used (FR-005 scenario 2) — `apps/api/tests/notifications/test_email_delivery.py`.

### Implementation for User Story 2

- [X] T025 [US2] Wire 002's password-reset/email-verification flows to call `create_notification.py` (T009) with the appropriate security-sensitive `event_type` (depends on T009).

**Checkpoint**: Email delivery independently functional and testable, layered on Phase 2's
foundation (T010 already implements the send logic; this phase wires the real trigger points).

---

## Phase 5: User Story 3 - Email delivery failure does not lose the notification (Priority: P1)

**Goal**: Delivery-failure resilience and distinct tracking (FR-007–FR-009).

**Independent Test**: Simulate SMTP failure, confirm in-app notification unaffected, failure status
recorded distinctly.

### Tests for User Story 3 ⚠️

- [X] T026 [P] [US3] Integration test: mocked `NotificationPort.send_email` returns `False` → `Notification` still created and visible (FR-007, SC-003) — `apps/api/tests/notifications/test_delivery_failure.py`.
- [X] T027 [P] [US3] Integration test: failed delivery recorded as `NotificationDelivery.status: failed`, distinct from `Notification.read` state (FR-008) — `apps/api/tests/notifications/test_delivery_failure.py`.
- [X] T028 [P] [US3] Integration test: failure reason inspectable without exposing SMTP credentials (FR-009) — `apps/api/tests/notifications/test_delivery_failure.py`.
- [X] T028a [P] [US3] Integration test: SMTP unconfigured (empty `SMTP_HOST`, a valid deployment state per 001) → email attempt fails cleanly via the existing adapter's contract, no exception raised, in-app notification unaffected (FR-015) — `apps/api/tests/notifications/test_delivery_failure.py`.

### Implementation for User Story 3

- [X] T029 [US3] Verify/harden T009/T010's write ordering (create `Notification` → attempt email → record `NotificationDelivery` regardless) with an explicit test-covered code path, not just incidental behavior (depends on T009, T010, T026).

**Checkpoint**: Delivery-failure resilience independently verified.

---

## Phase 6: User Story 4 - User configures baseline notification preferences (Priority: P3)

**Goal**: Preference configuration, security-category lock, safe default (FR-010–FR-012).

**Independent Test**: Disable a category, confirm email skipped but in-app notification still
created; confirm security-sensitive categories always still email.

### Tests for User Story 4 ⚠️

- [X] T030 [P] [US4] Integration test: disable a category → email skipped (`status:
  skipped_by_preference`), in-app notification still created (FR-010) — `apps/api/tests/notifications/test_preferences.py`.
- [X] T031 [P] [US4] Integration test: security-sensitive event still emails regardless of preference (FR-011, SC-001) — `apps/api/tests/notifications/test_preferences.py`.
- [X] T032 [P] [US4] Integration test (negative path): attempt to configure a security-sensitive category → 400 `category_not_configurable` (FR-011, CHK005) — `apps/api/tests/notifications/test_preferences.py`.
- [X] T033 [P] [US4] Integration test: user with no preferences set receives email for all non-security-sensitive categories (FR-012) — `apps/api/tests/notifications/test_preferences.py`.

### Implementation for User Story 4

- [X] T034 [US4] Implement `apps/api/src/agenith/notifications/application/set_preferences.py` — rejects security-sensitive category configuration attempts (depends on T008).
- [X] T035 [US4] Implement API routes (GET/PUT preferences) in `apps/api/src/agenith/notifications/api/routes.py` (depends on T034, T020).
- [X] T036 [P] [US4] Implement `apps/web/src/features/notifications/NotificationPreferencesPanel.tsx`.

**Checkpoint**: Preferences independently functional and testable.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T037 [P] Add pt-BR/en-US translation keys for inbox/preferences UI strings in `apps/web/src/features/notifications/i18n/messages.ts` (Constitution XIII) — distinct from T006's email-template localization.
- [x] T038 Full quickstart.md validation run (all 4 scenarios) against a local environment. (scripts/validate/check_017_notifications.py — 26 checks live; SMTP-failure path covered by unit tests, documented skip)
- [X] T039 [P] API documentation review: confirm `contracts/notifications-api.md` matches final route implementations exactly.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, wires real trigger points onto
  Phase 2's send logic) → Phase 5 (US3, verifies Phase 2/4's failure-resilience behavior) → Phase 6
  (US4, preferences layer onto Phase 4's send path) → Phase 7 (Polish).
- Phase 4 and Phase 5 are tightly coupled (both exercise the same T009/T010 send path) — Phase 5's
  verification naturally follows Phase 4's wiring.

## Parallel Execution Examples

- Within Phase 2: T006, T007 in parallel (different files) after T004/T005 land.
- Within Phase 3: T014-T018 (all test files) in parallel.
- Within Phase 4: T023-T024 (test files) in parallel.
- Within Phase 6: T030-T033 (all test files) in parallel.

## Suggested MVP Scope

User Story 1 + User Story 2 + User Story 3 (Phases 3-5) together: in-app notifications, email
delivery, and failure resilience. This is the smallest complete, safety-critical slice per the
backlog's own acceptance baseline — preferences (Story 4) are a refinement layered on top.
