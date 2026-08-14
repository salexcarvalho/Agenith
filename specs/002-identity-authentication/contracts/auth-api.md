# Contract: Authentication Endpoints

All endpoints under `/auth`. Error responses use a standardized shape (per
`docs/architecture/SECURITY.md`'s "standardized validation errors without stack leakage") —
`{"error": {"code": "...", "message": "..."}}` — not detailed further here since exact codes are
plan/implementation detail.

## `POST /auth/register`

**Request**: `{"email": string, "password": string}`

**Response 201**: `{"status": "registered", "verification_required": true}` (FR-001, FR-002)

**Response 422**: password policy violation, naming which rule failed (FR-001's "explains which
policy requirement was not met").

**Non-enumeration guarantee** (not 409/200-with-different-body): when the email is already
registered, the response is indistinguishable in status/shape (still 201, same body shape as the
example above) from a fresh registration's happy path at the transport level — exact
non-enumerating response design is a plan/task detail; the contract-level guarantee is
FR-004/SC-006 (no enumeration signal).

## `POST /auth/verify-email`

**Request**: `{"token": string}`

**Response 200**: `{"status": "verified"}` (FR-002 acceptance #2)

**Response 400**: token invalid, expired, or already used — generic message, no distinction
between the three reasons (consistent with FR-013's "without revealing further detail").

## `POST /auth/login`

**Request**: `{"email": string, "password": string}`

**Response 200**: Sets the session cookie (research.md transport decision) and a non-HttpOnly
`agenith_csrf` cookie (CSRF double-submit token), and returns
`{"status": "ok", "session_token": string, "csrf_token": string}` — `session_token` present for
non-cookie clients; `csrf_token` is the same value as the `agenith_csrf` cookie, provided in the
body so a JS client doesn't have to parse cookies to read a non-HttpOnly value.

**Response 401**: invalid credentials (generic — FR-005, does not indicate which field was wrong).

**Response 403**: `{"error": {"code": "email_not_verified"}}` (FR-003).

**Response 429**: rate-limited (FR-018), `Retry-After` header present.

## `POST /auth/logout`

**Request**: none (session identified by cookie/token).

**Response 200**: current session revoked (FR-007).

## `POST /auth/logout-all`

**Response 200**: all of the caller's sessions revoked (FR-008).

## `POST /auth/password-reset/request`

**Request**: `{"email": string}`

**Response 200** (always, regardless of match): `{"status": "ok"}` (FR-010, SC-006 —
non-enumerating).

## `POST /auth/password-reset/confirm`

**Request**: `{"token": string, "new_password": string}`

**Response 200**: password updated, all sessions for that account invalidated (FR-012, FR-014).

**Response 400**: token invalid/expired/used, or new password fails policy (FR-013).

## `GET /auth/sessions`

**Response 200**: `{"sessions": [{"id": string, "created_at": string, "last_used_at": string,
"client_descriptor": string, "is_current": boolean}]}` (FR-015).

## `DELETE /auth/sessions/{id}`

**Response 200**: that session revoked (FR-016). Works whether `{id}` is the caller's current
session or another one of their own sessions; MUST reject (403/404) attempts to revoke a session
belonging to a different user.

## Authenticated-request contract

Every endpoint outside the `/auth/register`, `/auth/verify-email`, `/auth/login`,
`/auth/password-reset/*` set requires a valid, non-expired, non-revoked session (cookie or bearer
token per research.md), enforced server-side (Constitution IV/V — authorization at the API
boundary, not client-trusted).

## CSRF contract (state-changing, cookie-authenticated endpoints)

`POST /auth/logout`, `POST /auth/logout-all`, and `DELETE /auth/sessions/{id}` additionally
require the double-submit CSRF token: the caller MUST send an `X-CSRF-Token` header whose value
matches the `agenith_csrf` cookie set at login. **Response 403** `{"error": {"code":
"csrf_token_invalid"}}` when the header is missing or does not match the cookie (Constitution XI
— CSRF protection for cookie-based mutation). `GET /auth/sessions` is read-only and exempt.
