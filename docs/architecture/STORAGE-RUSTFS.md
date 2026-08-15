# Storage — RustFS via S3 adapter

## Decision

Default self-hosted object storage is RustFS. Application modules depend on `StoragePort`; infrastructure implements an S3-compatible adapter.

```text
Domain/Application
     |
 StoragePort
     |
S3StorageAdapter
     |
   RustFS
```

## Initial objects

- attachments;
- avatars;
- brainstorm images;
- documents;
- generated agent artifacts.

## Security requirements

- private buckets by default;
- server-generated object keys;
- scoped presigned URLs where direct access is used;
- MIME/type/size validation;
- malware scanning extension point for uploads;
- object metadata does not replace relational authorization;
- backups tested independently from PostgreSQL backups.

## Portability

A future installation may replace RustFS with another sufficiently compatible S3 implementation without changing domain/application logic.

## Delete retention & purge (feature 008)

Deleting a `FileAttachment` sets `deleted_at`/`deleted_by` immediately — it stops appearing in listings and download-url requests in the same response, with no synchronous storage call (research.md Decision 4 of `specs/008-files-storage/`). The underlying RustFS object is removed later by `agenith.files.application.purge_expired.purge_expired(db, storage)`, which queries `FileRepository.list_purge_eligible()` (`deleted_at` older than a 30-day retention window, `purged_at IS NULL`), calls `StoragePort.delete` for each, and marks `purged_at`.

**Operational gap**: this codebase has no job-scheduling infrastructure yet (no Celery/APScheduler/cron runner). `purge_expired` exists as a plain function with no invocation trigger — it must currently be run manually (e.g. an ops shell invocation, or wired into a one-off script) until a dedicated scheduling feature exists. This is a deliberate, recorded scope boundary (research.md Decision 4), not an oversight: introducing a scheduler dependency was judged disproportionate to this feature's scope. Track wiring this into an automatic periodic trigger under a future scheduling/observability feature.
