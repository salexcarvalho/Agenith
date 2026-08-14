# Data Model: Mobile Foundation

This feature introduces no new backend entities and no backend migrations — it is a frontend-only
(mobile client) feature consuming 002/003/005's existing API contracts as-is (Constitution V,
`docs/architecture/MOBILE.md`'s "do not duplicate business rules in the app").

## Local (device-only) state

Not a server-side data model — documented here for completeness since the plan/tasks reference it.

| Item | Storage mechanism | Notes |
|---|---|---|
| Session token | Expo SecureStore | The only persisted credential (FR-002); cleared on logout (FR-003) or auth-failure detection (FR-004) |
| Language/theme preference (cached) | In-memory / standard Expo persistence (non-secure), sourced from the account's server-side preference (002/005) | Not a secret; read from the API on load, not independently authoritative — the server-side preference remains the source of truth |

No local database, no offline data cache (research.md Decision 4).
