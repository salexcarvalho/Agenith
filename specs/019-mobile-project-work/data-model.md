# Data Model: Mobile Project Work

This feature introduces no new backend entities and no backend migrations — it is a frontend-only
(mobile client) feature consuming 006/007/012/013's existing API contracts as-is (Constitution V).

## Local (device-only) state

No new local storage beyond what 018 already established (session token via SecureStore). This
feature does not cache Idea/Task/approval data locally — all views are fetched fresh from the API
per screen load, consistent with 018's no-offline-cache precedent (research.md Decision 4 of 018).
