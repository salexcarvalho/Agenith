# Tasks: Identity & Authentication

**Input**: Design documents from `/specs/002-identity-authentication/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/auth-api.md](contracts/auth-api.md)

**Tests**: Included — Constitution XVI (Quality gates) and plan.md's Testing Strategy require unit + integration tests, including named negative paths. Not optional for this feature.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P1/P2/P3) for independent implementation/testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

Extends the `001` monorepo (see plan.md Project Structure): `apps/api/src/agenith/identity/{api,application,domain,infrastructure}/`, `apps/api/src/agenith/notifications/`, `apps/api/tests/identity/`, `apps/api/migrations/versions/`, `apps/web/src/auth/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the one new backend dependency and scaffold module directories.

- [x] T001 Add `argon2-cffi` to `apps/api/pyproject.toml` dependencies and lock/install it (research.md: password hashing).
- [x] T002 [P] Create empty module skeletons: `apps/api/src/agenith/identity/{api,application,domain,infrastructure}/__init__.py` and `apps/api/src/agenith/notifications/__init__.py`.
- [x] T003 [P] Create test directories `apps/api/tests/identity/__init__.py` and `apps/api/tests/notifications/__init__.py`.

**Checkpoint**: Dependency installed, module tree exists.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Domain tables, ORM models, and the migration every user story's persistence depends on. No user story can be implemented until this phase is done.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [x] T004 Define SQLAlchemy ORM models for `User`, `EmailVerificationToken`, `PasswordResetToken`, `Session`, `AuthAuditEvent` in `apps/api/src/agenith/identity/infrastructure/models.py` per data-model.md field tables (citext/unique email, FKs, timestamptz columns, nullable `used_at`/`revoked_at`/`metadata` per entity).
- [x] T005 Generate the first real Alembic migration `apps/api/migrations/versions/<rev>_identity_tables.py` creating the 5 tables + required indexes/uniques (email unique case-insensitive, token_hash unique) from T004's models.
- [x] T006 [P] Implement `apps/api/src/agenith/identity/domain/entities.py` — framework-free dataclasses for User, Session, EmailVerificationToken, PasswordResetToken (domain layer, no SQLAlchemy import, per Constitution VII).
- [x] T007 [P] Implement `apps/api/src/agenith/identity/domain/errors.py` — domain error types (e.g., `InvalidCredentials`, `AccountNotVerified`, `TokenInvalid`, `SessionNotFound`, `RateLimited`) used across all use cases, never leaking to HTTP layer directly.
- [x] T008 [P] Implement `apps/api/src/agenith/identity/domain/password_policy.py` — validates min 8 chars + upper/lower/number/symbol (FR-001), returns which rule(s) failed.
- [x] T009 Implement `apps/api/src/agenith/identity/infrastructure/repository.py` — repository functions for User/Session/tokens CRUD against T004's models (create, get_by_email, get_by_id, save, list_active_sessions_for_user, etc.).
- [x] T010 [P] Implement `apps/api/src/agenith/notifications/port.py` (`NotificationPort` — `send_email(to, subject, body)`) and `apps/api/src/agenith/notifications/smtp_adapter.py` (smtplib-backed adapter implementing the port; research.md).
- [x] T011 [P] Implement `apps/api/src/agenith/identity/infrastructure/rate_limiter.py` — Redis-backed fixed-window limiter using `auth:login_attempts:{email}` key pattern (data-model.md), contract-level interface mirroring `001`'s `StoragePort` testing pattern.
- [x] T012 [P] Implement `apps/api/src/agenith/identity/infrastructure/audit.py` — writes `AuthAuditEvent` rows for the 9 event types in data-model.md (`registration`, `login_success`, `login_failure`, `logout`, `logout_all`, `password_reset_requested`, `password_reset_completed`, `session_revoked`, `rate_limit_blocked`).
- [x] T013 Wire the `identity` module's router placeholder into `apps/api/src/agenith/main.py` (empty `APIRouter` under `/auth`, populated incrementally by each user story below).

### Foundational tests

- [x] T014 [P] Unit tests for `password_policy.py` in `apps/api/tests/identity/test_password_policy.py` — table-driven, all 4 character-class rules + length.
- [x] T015 [P] Unit tests for token hash/expiry logic (no DB) in `apps/api/tests/identity/test_token_lifecycle.py`.
- [x] T016 [P] Contract-level tests for the rate limiter against a fake/stub Redis client in `apps/api/tests/identity/test_rate_limit.py`.
- [x] T017 [P] Unit test for `smtp_adapter.py` in `apps/api/tests/notifications/test_smtp_adapter.py` (mocked SMTP).
- [x] T018 Migration test in `apps/api/tests/test_migrations.py` (extend `001`'s pattern) asserting the 5 identity tables and their uniques/indexes exist after upgrade, and that downgrade cleanly reverses.

**Checkpoint**: Foundation ready — tables migrated, domain/infrastructure primitives testable in isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Create and verify an account (Priority: P1) 🎯 MVP

**Goal**: Registration with password-policy validation, non-enumerating duplicate handling, email verification token issuance/consumption (FR-001–FR-004, FR-017 partial).

**Independent Test**: Register with valid email/password → account created unverified → verification email sent → submit token → account verified → pre-verification login attempt is denied with "verification required".

### Tests for User Story 1 ⚠️

- [x] T019 [P] [US1] Integration test: successful registration → 201, unverified state, verification email queued — `apps/api/tests/identity/test_register.py`.
- [x] T020 [P] [US1] Integration test: registration with policy-violating password → 422 naming the failed rule — `apps/api/tests/identity/test_register.py`.
- [x] T021 [P] [US1] Integration test: registration for an already-registered email → response indistinguishable in shape/status from fresh registration (FR-004/SC-006) — `apps/api/tests/identity/test_register.py`.
- [x] T022 [P] [US1] Integration test: verify-email with valid unexpired token → 200 verified; login before verification → 403 `email_not_verified` — `apps/api/tests/identity/test_verify_email.py`.
- [x] T023 [P] [US1] Integration test: expired or already-used verification token → 400 generic message, no distinction between reasons — `apps/api/tests/identity/test_verify_email.py`.
- [x] T024 [P] [US1] Integration test: requesting a new verification token invalidates the previous unused one (Edge Cases) — `apps/api/tests/identity/test_verify_email.py`. **Deviation**: no `/auth/*` contract endpoint re-issues a verification token for an already-registered email (register.py intentionally never re-issues on duplicate registration, to preserve FR-004 non-enumeration), so this is tested by exercising `EmailVerificationTokenRepository.invalidate_unused_for_user` directly (`test_repository_invalidate_unused_tokens_for_user`) rather than through the HTTP contract. A dedicated resend-verification endpoint would need a spec/contract addition — out of scope here.

### Implementation for User Story 1

- [x] T025 [US1] Implement `apps/api/src/agenith/identity/application/register.py` — validates password policy (T008), hashes with Argon2id, creates unverified `User` (T009), issues `EmailVerificationToken` (1h TTL per FR-002), sends via `NotificationPort` (T010), writes `registration` audit event (T012); non-enumerating response for existing email (FR-004).
- [x] T026 [US1] Implement `apps/api/src/agenith/identity/application/verify_email.py` — validates token (`used_at IS NULL AND expires_at > now()`), marks `email_verified_at`, marks token used, generic error for expired/used/invalid (FR-013 semantics reused here per FR-002/FR-003).
- [x] T027 [US1] Add `POST /auth/register` and `POST /auth/verify-email` routes to `apps/api/src/agenith/identity/api/router.py` per contracts/auth-api.md, wired to T025/T026.
- [x] T028 [US1] Apply registration rate-limiting (T011) per FR-018's "reasonable rate-limiting" for registration.

**Checkpoint**: User Story 1 independently functional — registration + verification flow complete and tested.

---

## Phase 4: User Story 2 - Log in, stay signed in, and log out (Priority: P1) 🎯 MVP

**Goal**: Login issuing a session (cookie + CSRF token per research.md), authenticated-request enforcement, logout/logout-all, 24h idle expiry, login rate-limiting (FR-005–FR-009, FR-018 login portion).

**Independent Test**: Login with valid verified credentials → session cookie set → authenticated GET succeeds → logout → same cookie no longer grants access.

### Tests for User Story 2 ⚠️

- [x] T029 [P] [US2] Integration test: successful login → 200, Set-Cookie present, `session_token` in body — `apps/api/tests/identity/test_login.py`.
- [x] T030 [P] [US2] Integration test: wrong password → 401 generic message not indicating which field was wrong — `apps/api/tests/identity/test_login.py`.
- [x] T031 [P] [US2] Integration test: unverified account login → 403 `email_not_verified` — `apps/api/tests/identity/test_login.py`.
- [x] T032 [P] [US2] Integration test: logout invalidates current session immediately (subsequent authenticated request → 401) — `apps/api/tests/identity/test_login.py`.
- [x] T033 [P] [US2] Integration test: logout-all invalidates every session for the account — `apps/api/tests/identity/test_login.py`.
- [x] T034 [P] [US2] Integration test: session idle beyond 24h is treated as expired on next request (simulate via `last_used_at` backdate) — `apps/api/tests/identity/test_login.py`.
- [x] T035 [P] [US2] Integration test: 6th failed login within 15 minutes for the same account → 429 with `Retry-After`; `rate_limit_blocked` audit event recorded — `apps/api/tests/identity/test_rate_limit.py`.

### Implementation for User Story 2

- [x] T036 [US2] Implement `apps/api/src/agenith/identity/application/login.py` — verifies credentials (Argon2id verify), checks `email_verified_at`, applies login rate-limiter (T011, 5/15min → 15min block per FR-018), creates `Session` (T009), writes `login_success`/`login_failure`/`rate_limit_blocked` audit events (T012).
- [x] T037 [US2] Implement `apps/api/src/agenith/identity/application/logout.py` — single-session and all-sessions revoke (`revoked_at` set), writes `logout`/`logout_all` audit events.
- [x] T038 [US2] Implement session-authentication dependency in `apps/api/src/agenith/identity/api/router.py` (or a shared `apps/api/src/agenith/identity/api/dependencies.py`) — reads session cookie, validates `revoked_at IS NULL AND now() - last_used_at <= 24h` (FR-009), updates `last_used_at`, rejects with 401 otherwise; enforces CSRF double-submit token on cookie-authenticated mutations (research.md).
- [x] T039 [US2] Add `POST /auth/login`, `POST /auth/logout`, `POST /auth/logout-all` routes per contracts/auth-api.md, wired to T036–T038.

**Checkpoint**: User Stories 1 AND 2 both independently functional — full register→verify→login→logout loop testable end-to-end.

---

## Phase 5: User Story 3 - Recover a forgotten password (Priority: P2)

**Goal**: Password-reset request/confirm with single-use hashed tokens, non-enumerating response, session invalidation cascade (FR-010–FR-014).

**Independent Test**: Request reset for known account → receive token → submit new password → old password fails, new password works, pre-reset sessions are dead.

### Tests for User Story 3 ⚠️

- [x] T040 [P] [US3] Integration test: reset-request for existing vs. non-existing email → identical response shape/status, no email sent for the second (FR-010/SC-006) — `apps/api/tests/identity/test_password_reset.py`.
- [x] T041 [P] [US3] Integration test: reset-confirm with valid token + policy-compliant password → 200, old password now fails, new password succeeds — `apps/api/tests/identity/test_password_reset.py`.
- [x] T042 [P] [US3] Integration test: reset-confirm invalidates all pre-existing sessions for the account (FR-014) — `apps/api/tests/identity/test_password_reset.py`.
- [x] T043 [P] [US3] Integration test: reset-confirm with expired or already-used token → 400 generic message (FR-013) — `apps/api/tests/identity/test_password_reset.py`.
- [x] T044 [P] [US3] Integration test: reset-confirm with policy-violating new password → 400/422 naming the failed rule — `apps/api/tests/identity/test_password_reset.py`.

### Implementation for User Story 3

- [x] T045 [US3] Implement `apps/api/src/agenith/identity/application/password_reset.py` — `request_reset` (non-enumerating, issues 1h-TTL hashed token per FR-011, sends via `NotificationPort`, `password_reset_requested` audit event) and `confirm_reset` (validates token, enforces password policy, updates `password_hash`, marks token used, revokes all sessions per FR-014, `password_reset_completed` audit event).
- [x] T046 [US3] Apply reset-request rate-limiting (T011) per FR-018's "reasonable rate-limiting" for password-reset-request.
- [x] T047 [US3] Add `POST /auth/password-reset/request` and `POST /auth/password-reset/confirm` routes per contracts/auth-api.md, wired to T045.

**Checkpoint**: User Stories 1–3 independently functional.

---

## Phase 6: User Story 4 - Review and revoke active sessions (Priority: P3)

**Goal**: Authenticated session listing and individual revoke, with strict ownership enforcement (FR-015, FR-016).

**Independent Test**: Log in from two simulated devices → list shows both → revoke one non-current session → only that session loses access.

### Tests for User Story 4 ⚠️

- [x] T048 [P] [US4] Integration test: `GET /auth/sessions` lists all of the caller's active sessions with `is_current` correctly flagged, excluding other users' sessions — `apps/api/tests/identity/test_sessions.py`.
- [x] T049 [P] [US4] Integration test: `DELETE /auth/sessions/{id}` on caller's own non-current session → 200, that session loses access, others remain valid — `apps/api/tests/identity/test_sessions.py`.
- [x] T050 [P] [US4] Integration test: `DELETE /auth/sessions/{id}` on the caller's current session → 200, caller is now logged out — `apps/api/tests/identity/test_sessions.py`.
- [x] T051 [P] [US4] Integration test (negative path): `DELETE /auth/sessions/{id}` targeting a session belonging to a different user → 403/404, not 200, and the target session remains active — `apps/api/tests/identity/test_sessions.py`.

### Implementation for User Story 4

- [x] T052 [US4] Implement `apps/api/src/agenith/identity/application/sessions.py` — `list_sessions` (owner-scoped) and `revoke_session` (owner-scoped, rejects cross-user target per contracts/auth-api.md), `session_revoked` audit event.
- [x] T053 [US4] Add `GET /auth/sessions` and `DELETE /auth/sessions/{id}` routes per contracts/auth-api.md, wired to T052.

**Checkpoint**: All 4 user stories independently functional.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: i18n coverage, audit-coverage verification, Web UI, and end-to-end validation across all stories.

- [x] T054 [P] Add `en-US`/`pt-BR` message keys for every auth-facing string (registration errors, login errors, verification, reset request/confirm, session list labels — including the non-enumerating generic messages) in `apps/web/src/auth/i18n/messages.ts`, extending `001`'s i18n pattern (FR-020/SC-005).
- [x] T055 [P] Parametrized i18n test asserting the same error condition returns the correct localized string for both `Accept-Language` values — `apps/api/tests/identity/test_i18n.py`.
- [x] T056 Audit-coverage test: run the full happy-path flow (register → verify → login → reset → logout) and assert exactly one `AuthAuditEvent` row exists per action, matching SC-004 — `apps/api/tests/identity/test_audit_coverage.py`.
- [x] T057 [P] Implement `apps/web/src/auth/api/authClient.ts` — fetch wrappers for all `/auth/*` endpoints using `credentials: 'include'` (no new web dependency per plan.md).
- [x] T058 [P] Implement Web pages `apps/web/src/auth/pages/{RegisterPage,VerifyEmailPage,LoginPage,ForgotPasswordPage,ResetPasswordPage,SessionsPage}.tsx`, reusing `001`'s `useTheme`/`useLocale` hooks (Constitution XIII/XIV).
- [x] T059 Wire auth routes into `apps/web/src/main.tsx`.
- [x] T060 Run `quickstart.md`'s 7 scenarios manually against a live `001`-provisioned stack (`make dev-up`) and record results.
      Re-run as `scripts/validate/check_002_identity.py`; 26 checks pass against a live stack.
      The run found that the login limiter counted every attempt and never reset on success,
      so five successful sign-ins in 15 minutes locked an account out — plan.md always said
      "5 failed attempts". Fixed with regression tests. Section 7 also asserted localized
      prose from the API, which contradicts Constitution XIII; the quickstart now checks the
      error-code contract instead, with the copy verified on the Web side.
      **Addendum (found during 005's live browser validation)**: the Web registration screen
      was completely unreachable — `AuthShell`'s view state never included `'register'`, so no
      user could create an account through the UI (API-level tests always call `register()`
      directly and never exercised the screen). Fixed by wiring the missing view + login↔register
      links in `apps/web/src/auth/AuthShell.tsx`; see `specs/005-i18n-theme-design-system/tasks.md`
      T048 for the full writeup and regression test.
- [x] T061 Update `docs/architecture/ARCHITECTURE.md` if implementation reveals any real deviation from the planned `identity`/`notifications` module shape (Constitution XX); otherwise no doc change needed.

**Checkpoint**: Feature complete, all quickstart scenarios pass, i18n and audit coverage verified.

---

## Dependencies & Execution Order

- **Phase 1 → Phase 2**: Setup must finish before Foundational (dependency installed, dirs exist).
- **Phase 2 blocks Phases 3–6**: no user story implementation starts before migration (T005) and shared primitives (T006–T012) exist.
- **US1 (Phase 3) and US2 (Phase 4) are both P1**: US2's session/login depends on US1's verified-account precondition being testable, but US2's *code* (login/logout/session-auth) only depends on Foundational, not on US1's route code — implement in listed order for a working demo path, but T036–T039 do not import from T025–T028.
- **US3 (Phase 5) depends on Foundational only** (reset doesn't require US1/US2 code, only the User/Session/PasswordResetToken primitives) — safe to build in parallel with US2 if staffed separately.
- **US4 (Phase 6) depends on US2's session infrastructure (T038's session-auth dependency)** being present, since listing/revoking sessions requires the authenticated-request mechanism.
- **Phase 7 depends on all of Phases 3–6** being complete (i18n/audit/UI/quickstart span every story).

### Parallel opportunities

- Within Phase 2: T006, T007, T008, T010, T011, T012 (different files, no cross-dependency) after T004/T005/T009 land.
- Within each user story's Tests sub-phase: all `[P]`-marked test tasks (different test functions/files) can run in parallel, and per constitution XVI must be written and failing before their sibling Implementation tasks.
- T057/T058 (Web) can proceed in parallel with Phase 7's backend tasks (T054–T056) once Phase 6 is done.

## Implementation Strategy

**MVP first**: Phases 1–4 (Setup, Foundational, US1, US2) deliver a working register→verify→login→logout loop — the minimum viable authentication slice. US3 (reset) and US4 (session management) are additive and independently deployable increments per spec.md's priority ordering.
