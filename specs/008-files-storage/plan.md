# Implementation Plan: Files & Storage

**Branch**: `008-files-storage` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/008-files-storage/spec.md`

## Summary

Extends 001's placeholder `apps/api/src/agenith/storage/{port.py,s3_adapter.py}` (currently
`ping()`-only) with real presigned upload/download operations, adds a new `files` module owning
`FileAttachment` metadata and tenant-scoped bucket/prefix policy, and wires authorization through
004's capability-matrix pattern (extended per 006/007/008's shared precedent). Presigned download
URLs re-validate Project access and use a short TTL on every request (human-confirmed decision),
never relying on long-lived link possession.

## Technical Context

**Language/Version**: Python 3.13 (backend, unchanged).

**Primary Dependencies**: `boto3` (already a dependency since 001/002, used for S3-compatible
presigned URL generation — `generate_presigned_url` for both `put_object`/`get_object`). No new
backend dependency.

**Storage**: PostgreSQL for `FileAttachment` metadata (system of record for what exists, per
Constitution X); RustFS (S3-compatible) for actual file bytes, accessed only through `StoragePort`
(Constitution VII, XIX) — RustFS itself is never a source of truth for *whether* a file exists from
the application's perspective, PostgreSQL is (a purged/missing storage object with a lingering
metadata row is a retention-window inconsistency to reconcile, not an authoritative-storage
question). No Redis usage.

**Testing**: pytest + FastAPI TestClient against real PostgreSQL, following 002-007's pattern.
Storage-layer tests use a real RustFS instance (via `make dev-up`, already provisioned by 001) or a
recorded/stubbed S3 client for unit-level presigned-URL-generation tests, mirroring 002's
`smtp_adapter.py` mocked-SMTP test pattern for the analogous vendor-boundary case.

**Target Platform**: Linux server (Docker Compose) — RustFS already provisioned in every
environment by 001.

**Project Type**: Backend API feature (no new frontend UI required by this feature's own acceptance
criteria, consistent with 006/007).

**Performance Goals**: No new performance target — presigned URL generation is a fast, local
cryptographic operation (no network round-trip to RustFS required to mint one).

**Constraints**: FR-006 requires re-validation + short TTL on every download-URL request (no
caching a "still authorized" result across requests); FR-011 requires credentials never leave the
server process.

**Scale/Scope**: 1 new module (`files`) for metadata/authorization, plus completing the 2 existing
placeholder files in `storage/` (not a new module — `storage` already exists as the
`StoragePort`/adapter home from 001).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | No autonomous behavior in this feature; every upload/delete is a direct authorized human action |
| III | Human-in-the-loop is a domain primitive | N/A | No approval-gated decision in this feature (uploads/deletes are direct actions, not proposals) |
| IV | Tenant and project isolation | Pass | FR-002's tenant-prefixed storage keys + FR-006's per-request re-validation are this feature's core expression of this principle |
| V | API-first architecture | Pass | Backend-only this feature |
| VI | Modular monolith before microservices | Pass | New `files` module (metadata/authorization) + completes existing `storage` module (adapter) — both align with a well-bounded monolith, no service extraction |
| VII | Domain rules do not depend on vendors | Pass | This feature's central purpose — `StoragePort` already scaffolded in 001 specifically to satisfy this; `files` module never imports `boto3`/RustFS types directly, only calls `StoragePort` |
| VIII | Administrator-governed AI | N/A | No AI in this feature |
| IX | Agents and skills are controlled capabilities | N/A | Not applicable |
| X | Data changes are migration-first | Pass | `FileAttachment` table via Alembic migration |
| XI | Security by default | Pass | This feature's central purpose — FR-006 (re-validated short-lived URLs), FR-011 (credentials server-side only) |
| XII | Auditability and traceability | Pass | FR-013 (uploader/deleter + timestamps) |
| XIII | i18n from first UI implementation | N/A | No UI in this feature's scope |
| XIV | Accessible light/dark UI | N/A | No UI in this feature's scope |
| XV | Docker-first self-hosting | Pass | RustFS already provisioned per-environment by 001; this feature adds no new infra |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | New endpoints, no existing contract touched; `StoragePort`'s existing `ping()` method is extended (new methods added), not changed |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL is authoritative for file *existence/metadata*; RustFS holds bytes only, per Constitution X read applied here |
| XIX | Storage is S3-compatible by contract | Pass | This feature's central purpose — SC-005 explicitly requires adapter-swappability |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/008-files-storage/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/storage/
├── port.py            # EXTENDED (001's placeholder): + presigned_upload_url(key, content_type,
│                       #   max_size) -> str, + presigned_download_url(key) -> str,
│                       #   + delete(key) -> None, alongside existing ping()
└── s3_adapter.py        # EXTENDED (001's placeholder): implements the new StoragePort methods
                          # via boto3's generate_presigned_url + delete_object

apps/api/src/agenith/files/
├── api/            # routes: request-upload-url, confirm-upload, request-download-url, delete
├── application/    # request_upload.py, confirm_upload.py, request_download.py, delete_file.py,
│                   # purge_expired.py (retention-window purge, invoked by a scheduled job or
│                   # manual trigger — plan-level detail, not a new background-infra decision;
│                   # research.md addresses this)
├── domain/         # entities.py (FileAttachment dataclass), errors.py (FileTooLarge,
│                   # DisallowedContentType, FileNotFound), filename_sanitizer.py
└── infrastructure/ # models.py, repository.py

apps/api/tests/storage/
├── test_s3_adapter.py     # extends 001's ping()-only test with presigned URL / delete coverage

apps/api/tests/files/
├── test_upload.py
├── test_download.py
├── test_delete_retention.py
└── test_tenant_isolation.py

apps/api/migrations/versions/
└── <rev>_file_attachments.py
```

**Structure Decision**: `storage` (adapter/port, vendor boundary) and `files` (metadata,
authorization, tenant policy) stay separate — `storage` has zero knowledge of Projects/tenancy
(Constitution VII: it's a generic port), `files` has zero knowledge of S3/RustFS specifics
(Constitution XIX: it only calls the port). This mirrors 002's `identity`/`notifications` split
(auth domain vs. generic delivery port).

## Testing Strategy

Per Constitution XVI and FR-006/FR-011, tests are required. Minimum scenarios beyond standard
positive-path CRUD:

1. **Tenant-prefixed storage keys**: two different Projects' files never share a storage key
   prefix, verified structurally (SC's tenant-isolation intent, mirrors 003's non-enumeration
   pattern applied to storage keys).
2. **Re-validation on every download request**: a user who loses Project access between an initial
   successful download and a second attempt is denied on the second attempt (SC-001).
3. **Short TTL enforcement**: issued presigned URLs carry the configured short expiry, verified via
   the adapter's generated URL parameters (SC-002).
4. **Size/type limit rejection before URL issuance**: an oversized/disallowed-type upload request
   never reaches `StoragePort` (SC-004) — the rejection happens in `files/application`, not
   discovered only after a failed storage-layer call.
5. **Credential non-exposure**: no API response body (upload-url, download-url, or error responses)
   ever contains `RUSTFS_ACCESS_KEY`/`RUSTFS_SECRET_KEY` values (SC-003).
6. **Adapter swappability**: `StoragePort`'s contract is satisfied by a second in-test fake
   implementation with zero `files/application` code changes (SC-005, structural test).
7. **Delete stops access immediately, purge is delayed**: a deleted file returns not-found on
   download immediately, but its underlying storage object is only actually removed after the
   retention window (or immediately, per the exact plan-level retention duration chosen —
   research.md resolves the specific behavior).
8. **Tenant isolation**: non-member gets non-enumerating denial on upload/download/delete requests
   for a Project's files, matching 002-007's established pattern.

## Complexity Tracking

*No violations — table omitted.*
