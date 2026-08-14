# Tasks: Mobile Foundation

**Input**: Design documents from `/specs/018-mobile-foundation/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/mobile-consumed-api.md](contracts/mobile-consumed-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 8 scenarios (token storage mechanism,
auth-failure redirect, tenancy-accurate navigation, empty state, language/theme parity, pre-auth
fallback, error/offline states, no mobile-only auth endpoint). Not optional.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P1/P2/P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

New Expo app at `apps/mobile/` (currently only `.gitkeep`). Tests in `apps/mobile/__tests__/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Actual Expo project scaffolding — this feature's first real code in `apps/mobile/`.

- [ ] T001 Initialize the Expo + Expo Router project structure in `apps/mobile/` (`package.json`, `app.json`/`app.config.ts`, base `app/_layout.tsx`), removing the placeholder `.gitkeep` (research.md Decision 1, per `docs/architecture/MOBILE.md`'s pre-committed stack).
- [ ] T002 [P] Add `expo-secure-store` dependency (research.md Decision 2).
- [ ] T003 [P] Create `apps/mobile/__tests__/` scaffold with the project's chosen test runner configuration (React Native Testing Library or Expo's recommended setup).

**Checkpoint**: Expo project boots (blank screen acceptable at this point).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API client, SecureStore wrapper, and i18n/theme scaffolding every user story depends
on.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [ ] T004 Implement `apps/mobile/src/auth/secureStore.ts` — thin wrapper around `expo-secure-store`, the ONLY token read/write path in the app (FR-002, research.md Decision 2).
- [ ] T005 Implement `apps/mobile/src/api/client.ts` — the shared API client calling 002/003's existing endpoints (contracts/mobile-consumed-api.md), attaching the token from T004, handling 401 responses uniformly (feeds FR-004's redirect logic).
- [ ] T006 [P] Implement `apps/mobile/src/i18n/` — reuses 005's translation-key structure/messages (FR-008), with device-system-locale fallback for pre-auth screens (FR-010).
- [ ] T007 [P] Implement `apps/mobile/src/theme/` — reuses 005's theme token structure (FR-009), with OS-level theme-change listening for "system" preference (Edge Cases).

### Foundational tests

- [ ] T008 [P] Test confirming `secureStore.ts` is the only module importing/calling `expo-secure-store` or any storage API for the token — no `AsyncStorage` fallback path exists anywhere in `src/auth/` (FR-002, SC-002, CHK001) — `apps/mobile/__tests__/auth/secureStore.test.ts`.
- [ ] T009 [P] Test confirming `client.ts` calls only endpoints matching 002/003's documented contracts — no mobile-specific endpoint path (FR-001, FR-013, SC-001) — `apps/mobile/__tests__/api/client.test.ts`.
- [ ] T010 [P] Test confirming i18n/theme modules import from a structure matching 005's key naming, not a parallel translation set (FR-008, FR-009) — `apps/mobile/__tests__/i18n/theme.test.ts`.

**Checkpoint**: Foundation ready — token storage, API client, i18n, and theme testable in
isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - User securely authenticates on mobile (Priority: P1) 🎯 MVP

**Goal**: Sign-in/sign-out flow with SecureStore-only persistence and auth-failure redirect
(FR-001–FR-004).

**Independent Test**: Sign in, confirm token in SecureStore only; sign out, confirm cleared;
simulate expired token, confirm redirect.

### Tests for User Story 1 ⚠️

- [ ] T011 [P] [US1] Test: sign in with valid credentials → navigates to main app, token persisted via T004 (FR-001) — `apps/mobile/__tests__/auth/signIn.test.ts`.
- [ ] T012 [P] [US1] Test: sign out → token cleared, server session invalidated via 002's existing logout call (FR-003) — `apps/mobile/__tests__/auth/signOut.test.ts`.
- [ ] T013 [P] [US1] Test: mocked 401 response on any API call → redirect to sign-in, stored token cleared (FR-004, CHK005) — `apps/mobile/__tests__/auth/authFailure.test.ts`.
- [ ] T014 [P] [US1] Test: invalid credentials → generic error, no email-existence distinction (User Story 1 scenario 4) — `apps/mobile/__tests__/auth/signIn.test.ts`.

### Implementation for User Story 1

- [ ] T015 [US1] Implement `apps/mobile/app/(auth)/sign-in.tsx` (depends on T005, T006, T007).
- [ ] T016 [US1] Implement sign-out action wired to T004/T005 (depends on T004, T005).
- [ ] T017 [US1] Implement auth-state routing logic in `apps/mobile/app/_layout.tsx` — redirects based on T004's stored-token presence and T005's 401 detection (depends on T004, T005).

**Checkpoint**: Authentication independently functional and testable.

---

## Phase 4: User Story 2 - User navigates their Organizations/Workspaces/Projects (Priority: P1)

**Goal**: Tenancy-accurate navigation, minimal Project overview, empty state (FR-005–FR-007).

**Independent Test**: Sign in with multi-Organization fixtures, confirm navigation matches
membership exactly; test zero-Organization empty state.

### Tests for User Story 2 ⚠️

- [ ] T018 [P] [US2] Test: multi-Organization/Workspace/Project fixture → navigation shows exactly the user's memberships (FR-005, SC-003, CHK004) — `apps/mobile/__tests__/navigation/tenancy.test.ts`.
- [ ] T019 [P] [US2] Test: opening a Project reaches a minimal overview screen (FR-006) — `apps/mobile/__tests__/navigation/projectOverview.test.ts`.
- [ ] T020 [P] [US2] Test: zero-Organization account → defined empty state, not blank (FR-007) — `apps/mobile/__tests__/navigation/emptyState.test.ts`.

### Implementation for User Story 2

- [ ] T021 [US2] Implement `apps/mobile/app/(tabs)/organizations/index.tsx` (depends on T005).
- [ ] T022 [US2] Implement `apps/mobile/app/(tabs)/organizations/[orgId]/workspaces/index.tsx` and the Projects-within-Workspace equivalent (depends on T005).
- [ ] T023 [US2] Implement `apps/mobile/app/(tabs)/.../projects/[projectId]/index.tsx` — minimal overview (depends on T005).
- [ ] T024 [US2] Implement the zero-Organization empty state component (depends on T021).

**Checkpoint**: Navigation independently functional and testable, layered on Phase 3's auth
foundation.

---

## Phase 5: User Story 3 - App respects the user's language and theme preferences (Priority: P2)

**Goal**: Language/theme parity with Web, pre-auth fallback (FR-008–FR-010).

**Independent Test**: Sign in with pt-BR/dark preferences, confirm rendering matches; check pre-auth
fallback to device settings.

### Tests for User Story 3 ⚠️

- [ ] T025 [P] [US3] Test: pt-BR account preference → UI text renders in pt-BR (FR-008, SC-005) — `apps/mobile/__tests__/i18n/rendering.test.ts`.
- [ ] T026 [P] [US3] Test: dark theme account preference → dark theme rendered; light/system also verified (FR-009, SC-005) — `apps/mobile/__tests__/theme/rendering.test.ts`.
- [ ] T027 [P] [US3] Test: pre-auth sign-in screen falls back to device system language/theme (FR-010) — `apps/mobile/__tests__/i18n/preAuthFallback.test.ts`.
- [ ] T028 [P] [US3] Test: OS theme change while app running (system-preference account) reflects without restart (Edge Cases) — `apps/mobile/__tests__/theme/systemChange.test.ts`.

### Implementation for User Story 3

- [ ] T029 [US3] Wire T006/T007's i18n/theme modules to load the account's server-side preference on app load, falling back to device settings pre-auth (depends on T006, T007, T005).

**Checkpoint**: Language/theme parity independently verified.

---

## Phase 6: User Story 4 - App handles network errors and offline state gracefully (Priority: P3)

**Goal**: Distinguishable error/offline states with retry (FR-011–FR-012).

**Independent Test**: Simulate connectivity loss and API errors, confirm distinguishable states and
working retry.

### Tests for User Story 4 ⚠️

- [ ] T030 [P] [US4] Test: simulated offline → clear connectivity-error indicator, not crash/silent failure (FR-011, SC-004) — `apps/mobile/__tests__/errors/offline.test.ts`.
- [ ] T031 [P] [US4] Test: mocked 5xx → distinguishable "unexpected error" state; mocked 404 → distinguishable "no access" state (FR-011) — `apps/mobile/__tests__/errors/apiErrors.test.ts`.
- [ ] T032 [P] [US4] Test: retry after transient error succeeds without app restart (FR-012) — `apps/mobile/__tests__/errors/retry.test.ts`.

### Implementation for User Story 4

- [ ] T033 [US4] Implement `apps/mobile/src/api/errorHandling.ts` — classifies connectivity/4xx/5xx into distinguishable states, exposes a retry mechanism (depends on T005).
- [ ] T034 [US4] Wire T033 into navigation/data-fetching screens from Phase 4 (depends on T033, T021-T023).

**Checkpoint**: Error/offline handling independently functional and testable.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T035 Full quickstart.md validation run (all 4 scenarios) against a local/simulated device.
- [ ] T036 [P] Documentation review: confirm `contracts/mobile-consumed-api.md` matches the final set of endpoints actually called.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, builds on Phase 3's auth) →
  Phase 5 (US3, layers onto Phase 2's i18n/theme foundation + Phase 4's screens) → Phase 6 (US4,
  layers error handling onto Phase 4's data-fetching screens) → Phase 7 (Polish).
- Phase 5 and Phase 6 both depend on Phase 4 but not on each other — MAY proceed in parallel.

## Parallel Execution Examples

- Within Phase 2: T006, T007 in parallel (different files) after T004/T005 land.
- Within Phase 3: T011-T014 (all test files) in parallel.
- Within Phase 4: T018-T020 (all test files) in parallel.
- Phase 5 (US3) MAY proceed in parallel with Phase 6 (US4) once Phase 4 is complete.

## Suggested MVP Scope

User Story 1 + User Story 2 (Phases 3-4) together: authenticate and navigate real Projects. This
is the smallest complete slice matching the backlog's own core acceptance baseline ("mobile can
securely authenticate and navigate user projects") — theme/i18n parity (Story 3) and error/offline
polish (Story 4) are valuable but not required for the app to be minimally usable.
