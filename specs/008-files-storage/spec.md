# Feature Specification: Files & Storage

**Feature Branch**: `008-files-storage`

**Created**: 2026-08-13

**Status**: Draft

**Input**: User description: "Introduce a storage abstraction backed by S3-compatible RustFS for
secure attachments and artifacts. Sources: PRD §20 (Files and object storage — StoragePort + S3
adapter, RustFS default self-hosted implementation, domain/application code never imports
RustFS-specific concepts; initial object types: attachments, avatars, brainstorm images, documents,
agent/run artifacts), Constitution VII (domain rules do not depend on vendors), XI (security by
default), XIX (storage is S3-compatible by contract). In scope: StoragePort abstraction, S3 adapter
configured for RustFS, buckets/prefix policy by environment and tenant, presigned upload/download
flow, attachment metadata in PostgreSQL, size/type limits and safe filenames, delete/retention
behavior. Out of scope: video streaming pipeline, public CDN, large dataset management. Dependency
001-foundation-monorepo-infra is complete — RustFS is already provisioned in every Compose
environment (dev/staging/homolog/prod), and `apps/api/src/agenith/storage/{port.py,s3_adapter.py}`
already exist as a health-check-only placeholder (`StoragePort.ping()`), explicitly commented as
deferring 'bucket lifecycle' to this feature. Dependency
003-organization-workspace-project (prepared this session, provisional pending human review) — file
metadata is Project-scoped tenant data. Presigned download URLs MUST re-validate the caller's
current Project access on every request and use a short TTL (human-confirmed decision this
session), so revocation takes effect on the next download request, consistent with the 'next
request denied' guarantee already established in 003/004/006/007 — not a longer-lived URL relying
on possession alone."

## Clarifications

### Session 2026-08-13

- Q: Should file size/content-type limits be a single global limit or vary by object type (avatars
  vs. documents vs. artifacts)? → A: Single global limit for this feature's initial scope, with the
  data model not precluding per-type limits being added later — not requested by the backlog brief
  or PRD §20, so not invented here.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Project member uploads an attachment (Priority: P1)

An authorized Project member uploads a file (e.g., an attachment to a Task or Idea) through a
presigned-upload flow — the server issues a short-lived, scoped upload URL, the client uploads
directly to storage, and the server records the resulting file's metadata.

**Why this priority**: This is the entry point of the entire feature — nothing else (download,
delete, retention) has meaning without a file existing first.

**Independent Test**: Can be fully tested by a Project member requesting an upload URL, uploading a
file to it, and confirming the resulting file's metadata is recorded and retrievable.

**Acceptance Scenarios**:

1. **Given** an authorized Project member, **When** they request an upload URL for a file within
   size/type limits, **Then** the system returns a short-lived presigned upload URL scoped to a
   tenant-prefixed storage location, and records pending file metadata.
2. **Given** a presigned upload URL, **When** the client completes the upload directly to storage,
   **Then** the file becomes retrievable and its metadata (filename, size, content type, uploader,
   timestamp) is finalized in PostgreSQL.
3. **Given** a file exceeding the configured size limit or of a disallowed content type, **When** an
   upload is requested, **Then** the system rejects the request before issuing any upload URL,
   explaining which limit was violated.
4. **Given** an uploaded filename containing characters unsafe for storage keys or display, **When**
   it is recorded, **Then** the system stores a sanitized/safe filename derivation without losing
   the original display name.

---

### User Story 2 - Project member downloads a private attachment (Priority: P1)

An authorized Project member requests to download a file belonging to their Project, and the system
issues a short-lived, freshly-authorized presigned download URL — access is re-validated on every
request, not granted once and reused indefinitely.

**Why this priority**: Equal priority to Story 1 — a file that can be uploaded but never securely
retrieved has no product value, and the re-validation-per-request behavior is this feature's central
security guarantee (human-confirmed this session).

**Independent Test**: Can be fully tested by an authorized member requesting a download URL,
confirming it works, then having their Project access revoked and confirming their next download-URL
request is denied.

**Acceptance Scenarios**:

1. **Given** a file belonging to a Project the user has access to, **When** they request a download
   URL, **Then** the system re-validates their current Project access and returns a short-lived
   presigned download URL (not a long-lived or permanent link).
2. **Given** a user with no access to the file's Project, **When** they request a download URL for
   it, **Then** the system denies the request without confirming the file's existence
   (non-enumeration, consistent with 002/003/004/006/007).
3. **Given** a user whose Project access was valid when a file was uploaded but has since been
   revoked, **When** they request a new download URL, **Then** the request is denied — no new URL
   is issued. A previously issued URL from before revocation is not proactively invalidated; this
   is an accepted, bounded residual-access window limited to the URL's short TTL (FR-006), the same
   trade-off already accepted by 003/004/006/007's "next request denied" revocation guarantee (none
   of those retroactively terminate already-granted access mid-flight either) — not a gap in this
   feature's design.
4. **Given** a previously issued presigned download URL, **When** its short TTL expires, **Then** it
   no longer grants access, requiring a fresh authorized request.

---

### User Story 3 - Project member deletes an attachment (Priority: P2)

An authorized Project member deletes a file they have permission to remove, which stops it from
being downloadable and applies the feature's retention policy rather than an unconditional
irreversible destroy.

**Why this priority**: Second priority — deletion matters once files exist and are actively managed
(Stories 1-2), but the feature has value without it initially (files can be uploaded/downloaded
without ever being deleted in an MVP sense).

**Independent Test**: Can be fully tested by an authorized member deleting a file, confirming it's
no longer downloadable, and confirming the retention behavior (soft-delete window vs. immediate
purge) matches this feature's defined policy.

**Acceptance Scenarios**:

1. **Given** a file the user has delete permission for, **When** they delete it, **Then** it is no
   longer returned in listings or downloadable by any user, immediately.
2. **Given** a deleted file, **When** the system's retention window is evaluated, **Then** the
   underlying storage object is purged only after that window elapses, not instantly on delete
   (soft-delete-then-purge, giving a recovery grace period) — unless the retention policy explicitly
   defines immediate hard-delete for this feature's initial scope (see Assumptions for the specific
   choice).
3. **Given** a user without delete permission for a file, **When** they attempt to delete it,
   **Then** the system denies the action.

---

### Edge Cases

- What happens when an upload is initiated (presigned URL issued) but the client never completes it?
  The system MUST NOT treat pending/incomplete uploads as valid files — a listing or reference query
  MUST only return finalized (upload-confirmed) file metadata, and abandoned pending records MUST be
  eligible for cleanup rather than accumulating indefinitely.
- What happens when the same filename is uploaded twice to the same Project? Filenames are not
  required to be unique — each upload gets a distinct stable storage key/identifier; duplicate
  display names are allowed (consistent with 003/006's "names not globally unique" precedent).
- What happens when a file is referenced by multiple entities (e.g., the same attachment linked from
  a Task and an Idea)? Out of scope for this feature's initial model — this feature establishes
  file-to-Project ownership; multi-entity reference/linking semantics belong to the referencing
  feature (007's `TaskAttachmentRef`, a future Idea-attachment equivalent), not to this feature's
  core storage contract.
- What happens when RustFS/the storage backend is temporarily unreachable during an upload-URL
  request? The system MUST return a clear service-unavailable response rather than a generic error,
  and MUST NOT record file metadata for an upload that was never actually issued a valid presigned
  URL.
- What happens when a user attempts to bypass the presigned-URL flow and access storage directly? Out
  of this feature's control surface — the storage backend's own access policy (bucket
  private-by-default, credentials server-side only) is what prevents this, not application logic;
  this feature's job is to never issue a URL to an unauthorized caller and never expose storage
  credentials to any client (FR-011).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a `StoragePort` abstraction that all application code depends
  on; domain and application layers MUST NOT import RustFS-specific or vendor-specific storage
  concepts directly (Constitution VII, PRD §20) — extending the existing placeholder
  `apps/api/src/agenith/storage/port.py`/`s3_adapter.py` from 001, not replacing them.
- **FR-002**: The system MUST allow an authorized Project member to request a presigned upload URL
  for a file, scoped to a tenant-prefixed storage location keyed by stable Organization/Project
  identifiers (not display names, which can change per 003's rename capability) so no tenant's
  files share a storage namespace with another's, and no valid storage key for one Project could be
  constructed or guessed to overlap another Project's namespace.
- **FR-003**: The system MUST reject an upload request exceeding a single global configured maximum
  size or using a disallowed content type, before issuing any presigned URL (Clarifications — a
  single global limit, not per-object-type, in this feature's initial scope).
- **FR-004**: The system MUST derive and store a safe filename/storage key from any uploaded
  filename, without losing the original display name shown to users.
- **FR-005**: The system MUST record file metadata (original filename, safe storage key, size,
  content type, uploader, Project association, creation timestamp) in PostgreSQL upon upload
  completion — pending (unconfirmed) uploads MUST NOT be treated as valid, listable files (Edge
  Cases).
- **FR-006**: The system MUST re-validate the requesting user's current Project access every time a
  download URL is requested, and MUST issue only a short-lived presigned download URL (minutes, not
  hours) — access is never granted by long-lived link possession alone (human-confirmed decision).
- **FR-007**: The system MUST NOT reveal the existence of a file to a user without valid Project
  access to it, consistent with the non-enumeration discipline established in 002/003/004/006/007.
- **FR-008**: The system MUST allow an authorized user to delete a file they have permission for,
  which MUST immediately stop it from appearing in listings or being downloadable by anyone.
- **FR-009**: Deleted files MUST follow this feature's defined retention behavior (Assumptions
  specifies the exact policy for this feature's initial scope) rather than each caller/feature
  inventing its own delete semantics.
- **FR-010**: The system MUST enforce, server-side, that only an authorized Project member with
  appropriate capability may upload, download, or delete a file associated with that Project —
  authorization is never inferred from client input (Constitution IV, XI, reusing 004's
  capability-check pattern, extended per 006/007's precedent).
- **FR-011**: Storage credentials (RustFS/S3 access key, secret key) MUST remain server-side only —
  never returned to any client in any response body, error message, or log accessible to a client,
  under any circumstance (Constitution XI). This is distinct from issuing a presigned URL itself:
  a presigned URL necessarily embeds a request signature cryptographically derived from the secret
  key (an inherent property of how S3-compatible presigning works), but does not expose the raw
  key material — issuing a presigned URL is not a credential leak, returning the raw access/secret
  key values would be.
- **FR-012**: The `StoragePort` contract MUST be implementable against any S3-compatible backend, not
  only RustFS — swapping the adapter MUST NOT require changes to domain/application code
  (Constitution XIX, backlog acceptance baseline).
- **FR-013**: The system MUST record who uploaded and who deleted each file, with timestamps
  (Constitution XII).

### Key Entities

- **FileAttachment**: Represents one uploaded file. Has original filename, safe storage key, size,
  content type, uploader, Project association, upload-confirmed state, creation timestamp, optional
  deletion timestamp (soft-delete per Assumptions).
- **StoragePort** (not a database entity — an application-layer contract/interface, already
  partially scaffolded in 001): Defines the operations (presigned upload URL, presigned download
  URL, delete) any S3-compatible adapter must implement.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of download-URL requests re-validate the requester's current Project access
  before issuing a URL — zero download URLs are issued to a caller who has lost access, verified by
  a representative negative-path test suite.
- **SC-002**: 100% of issued presigned URLs (upload and download) expire within the configured
  short TTL, verified by a representative test.
- **SC-003**: Zero storage credentials appear in any API response body or client-visible location,
  verified by a representative response-shape audit.
- **SC-004**: 100% of uploads exceeding size/type limits are rejected before any presigned URL is
  issued, verified by a representative test suite.
- **SC-005**: The `StoragePort` contract can be satisfied by a second, independently-implemented
  S3-compatible adapter (e.g., a test double or an alternate provider) without any domain/application
  code change, verified by a structural review (Constitution XIX, mirrors 006/007's structural
  success criteria pattern).

## Assumptions

- **Retention policy for this feature's initial scope**: soft-delete (marks `deleted_at`,
  immediately excluded from listings/downloads) followed by a purge after a fixed grace window
  (e.g., 30 days) rather than instant hard-delete — this is a reasonable default balancing recovery
  safety against unbounded storage growth, and matches the "delete/retention behavior" the backlog
  brief explicitly asks this feature to define, not defer. The exact grace-window duration is a
  plan-level tunable, not a product decision requiring further human input.
- Presigned URL short TTL (human-confirmed this session) is a specific duration (e.g., 5 minutes) —
  the exact number is a plan-level tunable within the "short, re-checked per request" decision
  already made, not a new decision.
- File-to-entity linking (which Task/Idea/etc. references a given file) is out of this feature's
  core scope — this feature owns file storage/metadata/access; 007's `TaskAttachmentRef` (already
  built as a structural hook) or an equivalent later linking mechanism is what associates a file
  with a specific Task/Idea, not this feature directly.
- Avatars, brainstorm images, documents, and agent/run artifacts (PRD §20's other initial object
  types) all use the same `FileAttachment`/`StoragePort` contract established here — this feature
  does not need type-specific tables per object type, just a generic attachment model those other
  features' contexts can reference.
- This feature builds on 001 (complete) and 003 (prepared this session, provisional) — if 003's
  human review materially changes Project/tenancy shape, this feature requires revalidation.
