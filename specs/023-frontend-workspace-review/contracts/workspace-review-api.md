# API Contracts (new endpoints only): Workspace Navigation & Visual Structural Review

Everything else this feature's screens need (Boards, Tasks, Files, Integrations, Runs) already
exists and is unchanged — see `research.md` for the reused-endpoint list. This file documents
only what's net-new.

## `GET /users/me`

Returns the signed-in user's identity for the header and Settings hub.

**Auth**: session required.

**Response 200**:
```json
{
  "id": "uuid",
  "email": "string",
  "display_name": "string | null",
  "avatar_url": "string | null"
}
```
`avatar_url` is a presigned, time-limited URL (same presign pattern as file downloads in spec
008) — never a raw storage key.

## `PUT /users/me`

Updates the signed-in user's display name.

**Auth**: session required. **Body**: `{ "display_name": "string | null" }` (null clears it).

**Response 200**: same shape as `GET /users/me`.

**Response 422**: display name fails validation (empty after trim, or over 100 chars).

## `POST /users/me/avatar`

Uploads (or replaces) the signed-in user's avatar. Follows the same upload-URL pattern as spec
008's file uploads: client requests a presigned upload URL, uploads directly to storage, then
confirms.

**Auth**: session required.

**Request** `POST /users/me/avatar/upload-url`: `{ "content_type": "image/png | image/jpeg | image/webp", "size_bytes": int }`

**Response 201**: `{ "upload_url": "string", "avatar_object_key": "string" }`

**Response 422**: content type not in the allowed image set, or size exceeds the same per-file
limit spec 008 already enforces.

**Request** `POST /users/me/avatar/confirm`: `{ "avatar_object_key": "string" }` — confirms the
upload completed; sets `UserProfile.avatar_object_key`/`avatar_content_type`.

## `DELETE /users/me/avatar`

Removes the signed-in user's avatar. **Auth**: session required. **Response 204**.

## `POST /auth/change-password`

In-session password change — independent of the existing forgot-password-by-email flow.

**Auth**: session required. **Body**: `{ "current_password": "string", "new_password": "string" }`

**Response 200**: `{ "status": "ok" }`

**Response 401**: `current_password` incorrect — distinct error code (`invalid_current_password`)
from the generic login-failure code, per spec Edge Cases.

**Response 429**: rate-limited, same mechanism as login (Constitution XI).

**Rate limit / session note**: does not silently revoke other sessions (spec Edge Cases) —
existing sessions remain visible/revocable via the existing `GET/DELETE /auth/sessions`
endpoints (feature 002), unchanged.

## `PATCH /projects/{project_id}` — already existed, not part of this feature's new surface

**Correction**: this was believed net-new when this contract was first written; it already
existed (feature 004, `PROJECT_MANAGER`-gated, `{ "name": str, "visibility": str }` body, 403 for
non-manager members, 404 non-enumeration otherwise). Kept here only as a pointer for the Settings
UI (T038/T040) — no backend change, see research.md's correction note.
