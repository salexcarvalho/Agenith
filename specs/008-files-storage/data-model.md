# Data Model: Files & Storage

## FileAttachment

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | Used in storage key (research.md Decision 5) |
| `organization_id` | UUID, FK → Organization, not null | Denormalized for storage-key/query convenience |
| `project_id` | UUID, FK → Project, not null | Tenant scope for authorization (FR-010) |
| `original_filename` | varchar, not null | Display name, unsanitized (FR-004) |
| `storage_key` | varchar, not null, unique | `{environment}/{organization_id}/{project_id}/{id}/{safe_filename}` (research.md Decision 5) |
| `content_type` | varchar, not null | Validated against the allowed-type list at upload-request time (FR-003) |
| `size_bytes` | bigint, not null | Validated against the global max at upload-request time (FR-003); finalized/confirmed at upload-completion time |
| `upload_confirmed_at` | timestamptz, nullable | `NULL` = pending (Edge Cases — not yet a valid listable file); set on upload completion (FR-005) |
| `uploaded_by` | UUID, FK → User, not null | |
| `deleted_at` | timestamptz, nullable | Soft-delete marker (FR-008, FR-009); `NULL` = active |
| `deleted_by` | UUID, FK → User, nullable | FR-013 |
| `purged_at` | timestamptz, nullable | Set when the underlying storage object is actually removed (research.md Decision 4); distinct from `deleted_at` |
| `created_at` | timestamptz, not null | |

**Listing/lookup rule**: any query returning "valid files" MUST filter
`upload_confirmed_at IS NOT NULL AND deleted_at IS NULL` (Edge Cases, FR-005, FR-008).

**Purge eligibility**: `deleted_at IS NOT NULL AND deleted_at < now() - retention_window AND
purged_at IS NULL` — the periodic purge job's query (research.md Decision 4).

## StoragePort (not a database entity — application-layer contract, extends 001's placeholder)

```python
class StoragePort(Protocol):
    def ping(self) -> bool: ...  # existing, from 001
    def presigned_upload_url(self, key: str, content_type: str, max_size_bytes: int) -> str: ...
    def presigned_download_url(self, key: str) -> str: ...
    def delete(self, key: str) -> None: ...
```

Both new URL methods use the configured short TTL (research.md Decision 3) internally — not a
caller-supplied parameter, so no application code can accidentally request a longer-lived URL than
policy allows.

## Validation rules (from Functional Requirements)

- `content_type`: MUST be in a configured allow-list; requests outside it are rejected before any
  `StoragePort` call (FR-003, Clarifications — single global limit).
- `size_bytes`: MUST NOT exceed a configured global maximum, checked both at upload-request time
  (client-declared size) and re-validated against the actual uploaded object's size at
  confirmation time (defense against a client lying about size in the request).
- `original_filename` → `storage_key`'s safe-filename segment: derived via sanitization (strip
  path separators, control characters, normalize to a safe character set) without mutating
  `original_filename` itself (FR-004).
- Download-URL requests MUST re-validate `project_id` membership via 004's capability chain on
  every request — no caching of a prior "authorized" result across requests (FR-006).
- Existence-check responses for any file the requester lacks Project access to MUST be 404, never
  a distinguishable 403 (FR-007, matching 002-007's non-enumeration discipline).
