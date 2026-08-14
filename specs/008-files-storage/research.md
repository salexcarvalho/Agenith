# Research: Files & Storage

## Decision 1: Extend 001's `StoragePort`/`S3StorageAdapter` in place, not a new abstraction

**Decision**: Add `presigned_upload_url`, `presigned_download_url`, `delete` methods to the existing
`apps/api/src/agenith/storage/port.py`'s `StoragePort` Protocol and `s3_adapter.py`'s
`S3StorageAdapter`, alongside the existing `ping()`.

**Rationale**: 001 explicitly built `ping()`-only and commented that "bucket lifecycle is a later
spec's concern (008-files-storage)" — this feature IS that later spec. Extending in place keeps one
`StoragePort` contract for the whole codebase rather than introducing a second, competing storage
abstraction, and preserves Constitution XVII's backward-compatible contract requirement (existing
`ping()` callers, e.g. a health-check endpoint from 001, are unaffected by additive methods).

**Alternatives considered**: A new `files/domain/StoragePort` distinct from the existing one —
rejected, would create two storage abstractions in the codebase, confusing which one domain code
should depend on, and wastes 001's already-built scaffold.

## Decision 2: Presigned URLs generated via `boto3`'s native `generate_presigned_url`, no manual signing

**Decision**: `S3StorageAdapter.presigned_upload_url`/`presigned_download_url` call
`self._client.generate_presigned_url(...)` (boto3's built-in AWS Signature V4 presigning), passing
`ExpiresIn` set to the configured short TTL.

**Rationale**: `boto3` is already a dependency (001/002); its presigned-URL generation is
purpose-built for exactly this S3-compatible use case and RustFS's S3 API compatibility (already
proven by 001's `ping()`/`list_buckets()` call working against it) means the same client generates
valid presigned URLs against RustFS without RustFS-specific code — directly serving Constitution
XIX's adapter-swappability requirement, since any other S3-compatible backend's `boto3` client would
generate presigned URLs the same way.

**Alternatives considered**: Manually implementing SigV4 signing — rejected, pure reinvention of
what `boto3` already does correctly and portably.

## Decision 3: Short TTL default is 5 minutes for both upload and download URLs

**Decision**: Presigned URL `ExpiresIn` defaults to 300 seconds, configurable via a `Settings`
field (e.g., `STORAGE_PRESIGNED_URL_TTL_SECONDS`), not hardcoded.

**Rationale**: 5 minutes is long enough for a typical upload/download to complete (even for
larger documents on a slow connection) while remaining "short-lived" per the human-confirmed
decision — short enough that a leaked URL (e.g., in a proxy log) has a narrow exploitation window,
consistent with FR-006's re-validation-per-request security intent. Configurable rather than
hardcoded follows Constitution XV's environment-configuration-driven deployment principle.

**Alternatives considered**: 60 seconds — rejected as potentially too tight for larger document
uploads on slower connections, risking spurious failures; 1 hour — rejected as inconsistent with
"short-lived" per the human-confirmed decision (would meaningfully weaken the revocation guarantee
window).

## Decision 4: Retention is soft-delete + 30-day purge, purge triggered by a periodic task, not real-time

**Decision**: `FileAttachment.deleted_at` is set immediately on delete (stops all access
immediately, FR-008); actual RustFS object removal happens via a `purge_expired.py` application
function invoked periodically (e.g., a daily scheduled job), not synchronously on delete.

**Rationale**: Immediate `deleted_at` satisfies FR-008's "immediately stop appearing/downloadable"
without requiring a synchronous, potentially-slow storage-delete call to block the delete-request's
response — and gives a 30-day recovery window before the object is actually gone, matching the
spec's Assumptions choice. A periodic purge job is simpler to reason about and test than a
time-delayed one-off task scheduler, and this codebase has no existing job-scheduling
infrastructure to build on yet (no Celery/APScheduler dependency currently) — introducing one is a
larger infrastructure decision than this feature's scope warrants; a simple periodic invocation
(e.g., an ops-triggered script or a future dedicated scheduling feature) is sufficient for now.

**Alternatives considered**: Synchronous hard-delete on request — rejected, no recovery window,
weaker than the retention policy the spec commits to; a dedicated task-queue/scheduler dependency
(Celery, APScheduler) — rejected as new infrastructure disproportionate to this feature's scope;
Redis-based delayed-job pattern — rejected per Constitution X's "Redis MUST NOT become a hidden
relational source of truth" concern extended to scheduling authority (PostgreSQL's `deleted_at` +
a periodic query remains authoritative for what needs purging).

## Decision 5: Tenant-prefixed storage keys use Organization+Project UUIDs, not names

**Decision**: Storage keys follow the pattern `{environment}/{organization_id}/{project_id}/{file_id}/{safe_filename}`,
using UUIDs, not Organization/Project display names.

**Rationale**: 003 established that Organization/Workspace/Project names are not required to be
unique and can change (rename endpoints exist); using stable UUIDs in storage keys avoids the
storage layer needing to handle renames, and avoids leaking potentially sensitive
Organization/Project names into storage-layer logs/paths. `{environment}` prefix reuses the same
per-environment isolation boundary already established by RustFS bucket configuration differing per
Compose environment (Constitution XV).

**Alternatives considered**: Name-based prefixes — rejected, would require key migration on every
rename (003 allows renames) and leaks names into storage paths unnecessarily.

## Decision 6: No new backend dependency

**Decision**: Zero new PyPI packages beyond the already-present `boto3`.

**Rationale**: Everything needed (presigned URLs, filename sanitization, metadata CRUD) is
achievable with `boto3` + the standard library + SQLAlchemy, following every prior feature's
established "no new dependency unless genuinely needed" pattern.

**Alternatives considered**: A dedicated filename-sanitization library — considered, but Python's
standard library (`re`/`unicodedata` for a slugify-style transform) is sufficient for this
feature's FR-004 requirement without adding a dependency for a small, well-understood problem.
