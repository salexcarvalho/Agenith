# Contract: Files & Storage Endpoints

All endpoints require a valid session plus a capability check against 004's extended matrix
(`file:upload`, `file:download`, `file:delete`). Unauthorized requests get **404**
(non-enumeration, FR-007).

Error responses: `{"error": {"code": "...", "message": "..."}}`.

## `POST /projects/{project_id}/files/upload-url`

**Request**: `{"filename": string, "content_type": string, "size_bytes": number}`

**Response 201**: `{"file_id": string, "upload_url": string, "expires_in": number}` — creates a
pending `FileAttachment` row (`upload_confirmed_at IS NULL`), returns a presigned PUT URL (FR-002).

**Response 422**: `{"error": {"code": "file_too_large" | "content_type_not_allowed", ...}}`
(FR-003) — no `FileAttachment` row created, no presigned URL issued.

## `POST /files/{file_id}/confirm-upload`

Called by the client after successfully uploading to the presigned URL.

**Response 200**: `{"id": string, "original_filename": string, "size_bytes": number,
"content_type": string, "uploaded_by": string, "created_at": string}` — sets
`upload_confirmed_at`, re-validates actual size against the declared/max size (data-model.md).

**Response 404**: caller lacks access, file does not exist, or was already confirmed/deleted.

## `GET /projects/{project_id}/files`

**Response 200**: `{"files": [{"id": string, "original_filename": string, "content_type": string,
"size_bytes": number, "uploaded_by": string, "created_at": string}]}` — only confirmed, non-deleted
files (data-model.md listing rule).

## `GET /files/{file_id}/download-url`

**Response 200**: `{"download_url": string, "expires_in": number}` — re-validates the caller's
current Project access on every call (FR-006), mints a fresh short-lived presigned GET URL.

**Response 404**: caller lacks access, or file does not exist/is deleted/unconfirmed
(non-enumeration — same response shape regardless of which is true).

## `DELETE /files/{file_id}`

**Response 200**: `{"status": "deleted"}` — sets `deleted_at`/`deleted_by` immediately (FR-008);
underlying storage object removal happens later via the periodic purge process (research.md
Decision 4), not synchronously in this response.

**Response 403**: caller lacks delete capability for this file/Project.

**Response 404**: file does not exist or is already deleted.
