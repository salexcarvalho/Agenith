# Feature Specification: Mobile Foundation

**Feature Branch**: `018-mobile-foundation`

**Created**: 2026-08-14

**Status**: Draft

**Input**: User description: "Create the React Native + Expo application foundation with auth,
navigation, theme/i18n and shared API integration. Sources: PRD §22 (Mobile — React Native + Expo;
full initial-scope list spans 018-020, this feature covers only the foundation slice: auth,
organization/workspace/project navigation, theme/i18n; full spatial brainstorm canvas explicitly
not a first mobile requirement), §6 (Authentication — email/password, email verification, forgot/
reset password, session management, logout current/all sessions, account language/theme
preferences — all already implemented by 002, this feature consumes them via the same public API,
not reimplementing them), §23 (Internationalization pt-BR/en-US from the beginning), Constitution
V (API-first — mobile consumes the same public API contracts as Web), XIII (i18n from first UI
implementation), XIV (accessible light/dark UI). In scope: Expo app structure, authentication/
session handling, Project/workspace navigation, pt-BR/en-US, light/dark/system theme, shared API
client/contracts where viable, secure local token storage, basic error/offline states. Out of
scope: full brainstorm canvas, push notifications (020), complete feature parity (ideas/tasks/
boards/comments/approvals/AI assistance/activity are 019's scope). Dependencies:
002-identity-authentication (already implemented), 003-organization-workspace-project,
005-i18n-theme-design-system (both prepared this session, provisional pending human review). This
is a greenfield mobile app — `apps/mobile/app/` contains only a `.gitkeep`, no Expo project, no
package.json exists yet (verified via direct directory listing, not assumed)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - User securely authenticates on mobile (Priority: P1)

A user opens the mobile app, signs in with the same credentials they use on Web (002's existing
auth API), and their session token is stored using the platform's secure storage mechanism, not
plain text.

**Why this priority**: Nothing else in this feature has meaning without authentication working
first — navigation, theme/i18n, and API integration all assume an authenticated session exists.

**Independent Test**: Can be fully tested by signing in with valid credentials on a physical/
simulated device, confirming access to the app's main navigation, and confirming the session token
is stored via the platform's secure storage API (not `AsyncStorage` plain text or equivalent).

**Acceptance Scenarios**:

1. **Given** a user with valid Agenith credentials, **When** they sign in on mobile, **Then** they
   authenticate against the same public API 002 already exposes for Web — no separate mobile-only
   auth endpoint is introduced.
2. **Given** a successful sign-in, **When** the session token is persisted, **Then** it is stored
   using the platform's secure storage mechanism (iOS Keychain / Android Keystore, via Expo's
   SecureStore or equivalent) — never plain `AsyncStorage` or unencrypted device storage (backlog
   acceptance baseline "secrets/tokens use platform-secure storage").
3. **Given** an authenticated session, **When** the user signs out (current session), **Then** the
   locally stored token is cleared and the API session is invalidated, reusing 002's existing
   logout-current-session mechanism.
4. **Given** invalid credentials, **When** submitted, **Then** the app shows a clear error without
   revealing whether the email exists (mirrors 002's existing non-enumerating auth-failure
   response).

---

### User Story 2 - User navigates their Organizations/Workspaces/Projects (Priority: P1)

An authenticated user sees a navigation structure reflecting the same Organization > Workspace >
Project tenancy hierarchy (003) they'd see on Web, and can move between levels.

**Why this priority**: Equal priority to Story 1 — navigation is the other half of "securely
authenticate and navigate user projects" (the backlog's core acceptance baseline); a working login
with no way to reach any Project content delivers no value.

**Independent Test**: Can be fully tested by signing in as a user with multiple Organizations/
Workspaces/Projects and confirming the navigation structure correctly reflects their actual
membership, matching what the same account would see on Web.

**Acceptance Scenarios**:

1. **Given** an authenticated user with membership in multiple Organizations, **When** they view
   the app's top-level navigation, **Then** they see exactly the Organizations they belong to —
   matching 003's tenancy rules, not a superset or subset.
2. **Given** an Organization, **When** the user drills into it, **Then** they see its Workspaces and,
   within a Workspace, its Projects — the same hierarchy navigation implies on Web.
3. **Given** a Project, **When** the user opens it, **Then** they reach a Project overview screen
   (a minimal landing point — detailed Idea/Task/Board views are 019's scope, not built here).
4. **Given** a user with no Organizations (a valid, if unusual, account state), **When** they sign
   in, **Then** the app shows an appropriate empty state, not a broken/blank screen.

---

### User Story 3 - App respects the user's language and theme preferences (Priority: P2)

The app renders in the user's configured language (pt-BR or en-US, per 002/005's account
preferences) and theme (light/dark/system), matching what the same account displays on Web.

**Why this priority**: Second priority — correctness here matters for the backlog's "theme/language
behave consistently" baseline, but the app is functionally usable (Stories 1-2) even before this is
verified to match Web exactly; it is a consistency requirement layered on top of a working app.

**Independent Test**: Can be fully tested by signing in with an account set to pt-BR and dark theme
and confirming the mobile app renders identically in language and theme to what the Web app would
show for the same account.

**Acceptance Scenarios**:

1. **Given** an account with a pt-BR language preference, **When** the mobile app loads, **Then** UI
   text renders in pt-BR — reusing the same translation-key structure 005 established for Web, not
   a separate mobile-only translation set.
2. **Given** an account with a dark theme preference, **When** the app loads, **Then** it renders in
   dark theme; the same applies for light and "system" (follow OS setting).
3. **Given** a device with no prior preference cached, **When** the app first loads (e.g.,
   pre-authentication, on the sign-in screen itself), **Then** it falls back to the device's system
   language/theme setting as a reasonable default, consistent with 005's own unauthenticated-visitor
   handling precedent.

---

### User Story 4 - App handles network errors and offline state gracefully (Priority: P3)

When the mobile app cannot reach the API (no connectivity, server error, timeout), it shows a clear,
recoverable error state rather than crashing or silently hanging.

**Why this priority**: Lowest priority — basic error/offline handling improves robustness but the
feature's core value (auth, navigation, theme/i18n) is fully demonstrable on a working connection;
this is a resilience refinement, not a blocking requirement for the other stories.

**Independent Test**: Can be fully tested by simulating a network failure (airplane mode, or a
mocked failing API) during a navigation action and confirming the app shows a clear error state with
a retry option, not a crash or infinite spinner.

**Acceptance Scenarios**:

1. **Given** no network connectivity, **When** the user attempts an action requiring the API,
   **Then** the app shows a clear "offline" or "connection error" indicator, not a silent failure or
   crash.
2. **Given** an API error response (4xx/5xx), **When** received, **Then** the app shows an
   appropriate error message, distinguishing at minimum between "you don't have access" and "an
   unexpected error occurred" (mirroring Web's non-enumeration discipline where applicable — a 404
   from the API means the same thing on mobile as on Web).
3. **Given** a transient error, **When** the user retries the action, **Then** the app attempts the
   request again without requiring a full app restart.

---

### Edge Cases

- What happens when a stored session token expires or is revoked server-side (e.g., via a
  logout-all-sessions action from Web, per 002/003's "next request denied" revocation guarantee)?
  The mobile app MUST detect the resulting authentication failure on its next API call and route the
  user back to the sign-in screen, clearing the now-invalid stored token — never silently retrying
  indefinitely with a dead token.
- What happens when the same account is simultaneously signed in on Web and mobile? Both sessions
  are independent per 002's existing session model — this feature does not need to build any new
  cross-device session-awareness; mobile simply reuses 002's existing multi-session support as-is.
- What happens when the device's OS-level theme changes while the app is running (for a user on
  "system" theme preference)? The app SHOULD reflect the change without requiring a restart —
  matching standard platform (iOS/Android) theme-following behavior, consistent with Expo's native
  appearance-change event support.
- What happens to the stored session token if the app is uninstalled and later reinstalled? Not a
  distinct requirement for this feature to define — SecureStore's platform-native lifecycle (iOS
  Keychain / Android Keystore) already clears app-scoped secure storage on uninstall by default; a
  reinstalled app simply has no token and starts at sign-in, which is already FR-004's
  no-valid-token behavior, not a new state to design for.
- What happens to any in-progress navigation position when a mid-session auth-failure redirect
  occurs (User Story 1's Edge Case)? Not a significant concern given this feature's own no-offline-
  cache scope (Assumptions) — since no local Project/Idea/Task data is cached, there is no
  meaningful local state to preserve or discard beyond the current screen position, which is
  naturally reset by the redirect to sign-in.
- What happens on a device/OS version below Expo's minimum supported baseline? Out of scope for this
  feature to define a specific minimum version matrix — that is a plan-level technical detail, not a
  product-requirements decision.
- What happens when a Project a user was viewing gets its access revoked (e.g., removed from the
  Project) while they're mid-session on mobile? Consistent with the "next request denied" revocation
  guarantee (003, reused here) — the currently-cached view may remain visible until the next API
  call, at which point access is denied per FR-004's error-handling requirement (User Story 4), not
  proactively pushed/invalidated by this feature (no realtime push mechanism is built here).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide an Expo-based React Native mobile application authenticating
  against 002's existing public API — no separate mobile-only authentication endpoint is introduced.
- **FR-002**: The mobile app MUST store the session token using the platform's secure storage
  mechanism (iOS Keychain / Android Keystore via Expo SecureStore or equivalent) — never plain
  unencrypted device storage (backlog acceptance baseline, User Story 1 scenario 2).
- **FR-003**: The mobile app MUST support signing out the current session, invalidating both the
  locally stored token and the server-side session via 002's existing logout mechanism.
- **FR-004**: The mobile app MUST detect an authentication failure (expired/revoked token) on any
  API call and route the user to the sign-in screen, clearing the invalid stored token (Edge Cases).
- **FR-005**: The mobile app MUST present a navigation structure reflecting the authenticated user's
  actual Organization/Workspace/Project membership (003), matching Web's tenancy visibility rules —
  no superset or subset.
- **FR-006**: The mobile app MUST provide a minimal Project overview screen reachable from
  navigation — detailed Idea/Task/Board content views are explicitly out of scope (019's scope).
- **FR-007**: A user with no Organization memberships MUST see an appropriate empty state, not a
  broken or blank screen (User Story 2 scenario 4).
- **FR-008**: The mobile app MUST render UI text in the account's configured language (pt-BR/
  en-US), reusing 005's translation-key structure rather than a separate mobile-only translation
  set.
- **FR-009**: The mobile app MUST render in the account's configured theme (light/dark/system),
  matching Web's theme behavior, including following OS-level theme changes for "system" preference
  users without requiring a restart (Edge Cases).
- **FR-010**: Before authentication (e.g., on the sign-in screen), the app MUST fall back to the
  device's system language/theme setting as a reasonable default (User Story 3 scenario 3).
- **FR-011**: The mobile app MUST show a clear, distinguishable error state for network
  connectivity failures and API error responses (4xx/5xx) — never a silent failure, crash, or
  infinite loading state (User Story 4 scenarios 1-2).
- **FR-012**: The mobile app MUST allow the user to retry a failed request without requiring a full
  app restart (User Story 4 scenario 3).
- **FR-013**: The mobile app's API client MUST consume the same versioned API contracts Web uses
  (Constitution V, backlog acceptance baseline "API behavior matches web contracts") — no
  mobile-specific API contract divergence.

### Key Entities

This feature introduces no new backend entities — it is a frontend-only (mobile client)
capability consuming 002/003/005's existing backend contracts as-is. No data-model.md entity list
applies beyond the mobile app's own local (non-persisted-server-side) session/preference cache,
which is a plan-level implementation detail, not a domain entity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of authentication attempts route through 002's existing public API, verified by
  the complete absence of any mobile-specific auth endpoint (FR-001).
- **SC-002**: Zero session tokens are ever written to unencrypted device storage, verified by a
  representative test/code-review check confirming SecureStore (or equivalent) is the only
  persistence path for the token (FR-002, SC mirrors backlog's core acceptance baseline).
- **SC-003**: 100% of navigation content reflects the authenticated user's actual membership,
  verified by a representative test suite with multi-Organization/Workspace/Project fixtures
  (FR-005).
- **SC-004**: 100% of API error responses (4xx/5xx) and connectivity failures produce a visible,
  distinguishable error state — zero silent failures or indefinite loading states, verified by a
  representative test suite (FR-011).
- **SC-005**: Language and theme rendering match Web's behavior for the same account state, verified
  by a representative test suite comparing rendered locale/theme output against 005's established
  behavior (FR-008, FR-009, SC mirrors backlog's "theme/language behave consistently" baseline).

## Assumptions

- This is a greenfield Expo project — `apps/mobile/app/` currently contains only a `.gitkeep`
  (verified via direct directory listing) — this feature performs the actual `expo init`-equivalent
  scaffolding, not an extension of existing mobile code.
- "Shared API client/contracts where viable" (backlog) means reusing the same OpenAPI-generated or
  hand-written contract types Web uses where the tooling supports cross-platform sharing — the exact
  code-sharing mechanism (a shared TypeScript package, generated client, etc.) is a plan-level
  technical decision, not a product requirement this spec needs to resolve.
- This feature builds on 003/005's patterns as provisional dependencies (both prepared this session
  pending human review) — if human review of either materially changes the tenancy hierarchy shape
  or the i18n/theme translation-key structure, this feature requires revalidation. 002 is a final
  (already-implemented) dependency.
- No offline data caching/sync is required — FR-011/FR-012's "offline states" means gracefully
  informing the user connectivity is unavailable and allowing retry, not caching Project data for
  full offline use (consistent with the backlog's "basic error/offline states" wording, not "offline
  mode").
- A minimum supported OS/Expo SDK version matrix is a plan-level technical detail (Edge Cases), not
  resolved at the requirements level in this spec.
