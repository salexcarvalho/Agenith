# Contract: User Account Lifecycle API

All endpoints require an authenticated session (`agenith_session` cookie) and CSRF token
(`X-CSRF-Token` header matching `agenith_csrf` cookie), per existing convention
(`identity/api/dependencies.py::verify_csrf`). All error bodies follow the existing
`{"error": {"code": "..."}}` shape.

## `POST /auth/account/deactivate`

Self-service deactivation of the caller's own account.

**Request body**: `{}` (no payload — acts on the authenticated caller)

**Responses**:
- `204 No Content` — deactivated; all of the caller's sessions revoked server-side; response clears the session cookie (same mechanism as existing logout).
- `409 Conflict` — `{"error": {"code": "last_active_owner", "organization_ids": ["<uuid>", ...]}}` — caller is the sole active OWNER of one or more Organizations.
- `401 Unauthorized` — not authenticated.

## `POST /organizations/{organization_id}/members/{user_id}/deactivate`

Administrative deactivation by an Organization ADMIN/OWNER.

**Authorization**: caller must hold `Capability.ASSIGN_ORG_ROLE` in `organization_id` (same capability already gating `PATCH /organizations/{id}/members/{user_id}`).

**Responses**:
- `204 No Content` — target deactivated; target's sessions revoked.
- `409 Conflict` — same `last_active_owner` shape as above (target is sole active OWNER of one or more Organizations, possibly including ones other than `organization_id`).
- `403 Forbidden` — caller lacks capability.
- `404 Not Found` — target is not a member of `organization_id` (existing 404-not-403 IDOR convention).

## `POST /auth/account/reactivate`

Self-service reactivation. Only succeeds if the caller's own account was self-deactivated.
Reachable pre-authentication (the account cannot log in), via the same
unauthenticated-but-rate-limited surface pattern as `POST /auth/password-reset/request`.

**Request body**: `{"email": "string"}`

**Responses**:
- `204 No Content` — reactivated. (Same generic-success response regardless of whether the email exists, mirroring the existing password-reset-request pattern to avoid account enumeration — see `identity` module precedent.)
- `422 Unprocessable Entity` — malformed email.
- Rate-limited via the existing `RateLimiter` pattern (`auth:reactivation_attempts` key prefix), mirroring `get_reset_request_rate_limiter`.

Internally: if the account is `inactive` and `deactivated_by_user_id == user.id` (self-deactivated), reactivate. If `inactive` and administratively deactivated, or `active`, or `deleted`, no state change occurs (response is still `204` to avoid enumeration) — an audit event is only written on an actual transition.

## `POST /organizations/{organization_id}/members/{user_id}/reactivate`

Administrative reactivation.

**Authorization**: caller must hold `Capability.ASSIGN_ORG_ROLE` in `organization_id`.

**Responses**:
- `204 No Content` — reactivated.
- `409 Conflict` — `{"error": {"code": "not_inactive"}}` — target is not currently `inactive`.
- `403 Forbidden` / `404 Not Found` — same convention as deactivate.

## `POST /auth/account/delete`

Self-service permanent deletion.

**Request body**: `{"confirmation": "DELETE"}`

**Responses**:
- `204 No Content` — anonymized, sessions revoked, cookie cleared.
- `422 Unprocessable Entity` — `{"error": {"code": "confirmation_mismatch"}}` — confirmation string does not equal `"DELETE"`.
- `409 Conflict` — `{"error": {"code": "last_active_owner", "organization_ids": [...]}}`.
- `401 Unauthorized` — not authenticated.

There is no administrative delete endpoint (Clarification Q1).

## `POST /organizations/{organization_id}/ownership-transfer`

Transfer the OWNER role to another existing member.

**Authorization**: caller must currently hold `OWNER` role in `organization_id`.

**Request body**: `{"to_user_id": "<uuid>"}`

**Responses**:
- `204 No Content` — `to_user_id` becomes OWNER, caller becomes ADMIN, audit entry `OWNERSHIP_TRANSFERRED` written.
- `404 Not Found` — `to_user_id` is not a member of `organization_id`.
- `403 Forbidden` — caller is not currently OWNER.
- `422 Unprocessable Entity` — `{"error": {"code": "self_transfer"}}` — `to_user_id` equals caller's own id.

## `GET /organizations/{organization_id}/members` (existing endpoint, additive response field)

Each member entry gains:
```json
{
  "user_id": "<uuid>",
  "role": "OWNER",
  "lifecycle_state": "active",
  "lifecycle_changed_at": null
}
```
Non-breaking per Constitution XVII (additive field only, existing clients unaffected).
