# Contract: User Preferences Endpoint

Requires a valid, non-expired, non-revoked session (`get_current_session`, reused from 002).

Error responses use the standardized shape: `{"error": {"code": "...", "message": "..."}}`.

## `GET /users/me/preferences`

**Response 200**: `{"locale": "en-US" | "pt-BR", "theme": "light" | "dark" | "system"}` — returns
the caller's saved preferences, or the FR-003/FR-006 defaults (`en-US`, `system`) if no
`UserPreference` row exists yet (no 404 — a missing row is a valid, default state, not an error).

## `PUT /users/me/preferences`

**Request**: `{"locale"?: "en-US" | "pt-BR", "theme"?: "light" | "dark" | "system"}` — partial
update, either or both fields.

**Response 200**: `{"locale": string, "theme": string}` — the full updated preference state.
Creates the `UserPreference` row on first write (lazy creation, data-model.md).

**Response 422**: invalid `locale`/`theme` enum value.
