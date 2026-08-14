# Quickstart: Mobile Foundation

## Prerequisites

- 002 (implemented), 003/005 (this session's design artifacts) available. A test account with
  known credentials, pt-BR language preference, dark theme preference, and membership in at least
  one Organization/Workspace/Project.

## Validation Scenario 1 — Authentication and secure storage (User Story 1)

1. Launch the app, sign in with the test account's credentials — expect navigation to the main
   (tabs) screen.
2. Inspect device storage (via Expo dev tools or platform inspection) — expect the session token
   present ONLY in SecureStore, absent from `AsyncStorage` or any plain-text location.
3. Sign out — expect redirect to sign-in, token cleared from SecureStore.
4. Sign in with an invalid password — expect a generic error, not an "email not found" vs. "wrong
   password" distinction.

## Validation Scenario 2 — Navigation matches tenancy (User Story 2)

1. As the test account, navigate Organizations → Workspaces → Projects — expect exactly the
   memberships the account actually has, matching what the same account sees on Web.
2. Open a Project — expect a minimal overview screen (not a broken/blank view).
3. Sign in as an account with zero Organizations — expect a defined empty state.

## Validation Scenario 3 — Language and theme (User Story 3)

1. With the test account's pt-BR/dark preferences, load the app — expect pt-BR text and dark theme.
2. Sign out (returning to the pre-auth sign-in screen) — expect it falls back to the device's
   system language/theme, not a hardcoded default.
3. Change the device's OS theme while the app is running (system-preference account) — expect the
   app reflects the change without restart.

## Validation Scenario 4 — Error and offline states (User Story 4)

1. Enable airplane mode, attempt a navigation action — expect a clear offline indicator, not a
   crash or infinite spinner.
2. Mock a 5xx API response — expect a distinguishable "unexpected error" state.
3. Mock a 404 (no access) — expect a distinguishable "no access" state, not conflated with the 5xx
   case.
4. Restore connectivity, retry — expect the action succeeds without requiring an app restart.

## Expected Outcome

All scenarios pass with zero plain-text token storage, zero mobile-specific auth/API endpoints, and
navigation/theme/language behavior matching Web for the same account state.
