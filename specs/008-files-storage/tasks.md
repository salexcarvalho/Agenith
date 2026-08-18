# Tasks: Files & Storage

**Input**: Design documents from `/specs/008-files-storage/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/files-api.md](contracts/files-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 8 scenarios (tenant-prefixed keys,
re-validation-per-request, short-TTL enforcement, size/type rejection before URL issuance,
credential non-exposure, adapter swappability, delete-immediate/purge-delayed, tenant isolation).
Not optional.

**Organization**: Tasks grouped by user story (US1–US3, per spec.md priorities P1/P1/P2).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3, or blank for Setup/Foundational/Polish

## Path Conventions

Extends existing `apps/api/src/agenith/storage/{port.py,s3_adapter.py}` (from 001). New module:
`apps/api/src/agenith/files/{api,application,domain,infrastructure}/`. Tests in
`apps/api/tests/{storage,files}/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New module skeleton (storage/ already exists from 001).

- [X] T001 [P] Create module skeleton `apps/api/src/agenith/files/{api,application,domain,infrastructure}/__init__.py`.
- [X] T002 [P] Create test directories `apps/api/tests/files/__init__.py` (`apps/api/tests/storage/` already exists from 001).
- [X] T003 [P] Add `STORAGE_PRESIGNED_URL_TTL_SECONDS` (default 300), `STORAGE_MAX_UPLOAD_SIZE_BYTES`, `STORAGE_ALLOWED_CONTENT_TYPES` fields to `apps/api/src/agenith/config.py`'s `Settings` (research.md Decision 3).

**Checkpoint**: Module tree exists, configuration extended.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Extended StoragePort, FileAttachment table, extended capability matrix.

**⚠️ CRITICAL**: Blocks all of Phase 3–5.

- [X] T004 Extend `apps/api/src/agenith/storage/port.py`'s `StoragePort` Protocol with `presigned_upload_url(key, content_type, max_size_bytes) -> str`, `presigned_download_url(key) -> str`, `delete(key) -> None`, alongside the existing `ping()` (research.md Decision 1).
- [X] T005 Extend `apps/api/src/agenith/storage/s3_adapter.py`'s `S3StorageAdapter` implementing the 3 new methods via `boto3`'s `generate_presigned_url`/`delete_object`, using `Settings.STORAGE_PRESIGNED_URL_TTL_SECONDS` (depends on T003, T004; research.md Decision 2).
- [X] T006 Define SQLAlchemy ORM model for `FileAttachment` in `apps/api/src/agenith/files/infrastructure/models.py` per data-model.md.
- [X] T007 Generate the Alembic migration `apps/api/migrations/versions/<rev>_file_attachments.py` creating the table (depends on T006).
- [X] T008 [P] Implement `apps/api/src/agenith/files/domain/entities.py` (FileAttachment dataclass) and `apps/api/src/agenith/files/domain/errors.py` (`FileTooLarge`, `DisallowedContentType`, `FileNotFound`), framework-free (Constitution VII).
- [X] T009 [P] Implement `apps/api/src/agenith/files/domain/filename_sanitizer.py` — derives a safe storage-key filename segment from an arbitrary `original_filename`, standard-library only (research.md Decision 6).
- [X] T010 [P] Implement `apps/api/src/agenith/files/domain/storage_key.py` — builds `{environment}/{organization_id}/{project_id}/{file_id}/{safe_filename}` keys from stable identifiers, never names (research.md Decision 5, FR-002).
- [X] T011 Extend `apps/api/src/agenith/memberships/domain/capability_matrix.py` (004, following 006/007's precedent) with File capabilities (`file:upload`, `file:download`, `file:delete`) mapped onto existing Project roles — additive only.
- [X] T012 Implement `apps/api/src/agenith/files/infrastructure/repository.py` — CRUD, `list_valid_for_project(project_id)` (filters `upload_confirmed_at IS NOT NULL AND deleted_at IS NULL`, data-model.md), `list_purge_eligible()` (depends on T006).

### Foundational tests

- [X] T013 [P] Unit tests for `filename_sanitizer.py` in `apps/api/tests/files/test_filename_sanitizer.py` — path separators/control characters stripped, original preserved separately.
- [X] T014 [P] Unit tests for `storage_key.py` in `apps/api/tests/files/test_storage_key.py` — two different Projects never produce overlapping key prefixes, keys use identifiers not names (SC's tenant-isolation intent, CHK005/CHK006).
- [X] T015 [P] Unit tests for `s3_adapter.py`'s new methods against a stubbed `boto3` client in `apps/api/tests/storage/test_s3_adapter.py` — presigned URLs carry the configured TTL (SC-002), extends 001's `ping()`-only test file.
- [X] T016 [P] Structural test: `StoragePort`'s contract is satisfied by a second, independent fake implementation with zero `files/application` code changes (SC-005) — `apps/api/tests/storage/test_storage_port_swappability.py`.
- [X] T017 Migration test in `apps/api/tests/test_migrations.py` (extends 002-007's pattern) asserting `FileAttachment` table exists with correct constraints, downgrade cleanly reverses (depends on T007).

**Checkpoint**: Foundation ready — storage port, key policy, sanitization testable in isolation,
user story implementation can begin.

---

## Phase 3: User Story 1 - Project member uploads an attachment (Priority: P1) 🎯 MVP

**Goal**: Presigned upload flow with size/type validation and safe filenames (FR-001–FR-005).

**Independent Test**: Request an upload URL, upload a file, confirm metadata recorded.

### Tests for User Story 1 ⚠️

- [X] T018 [P] [US1] Integration test: request upload URL → 201, pending `FileAttachment` created — `apps/api/tests/files/test_upload.py`.
- [X] T019 [P] [US1] Integration test: confirm-upload → 200, `upload_confirmed_at` set, file appears in listings — `apps/api/tests/files/test_upload.py`.
- [X] T020 [P] [US1] Integration test (negative path — size/type, SC-004): oversized or disallowed-content-type request → 422, before any `StoragePort` call — `apps/api/tests/files/test_upload.py`.
- [X] T021 [P] [US1] Integration test: filename with unsafe characters → safe storage key derived, original filename preserved for display — `apps/api/tests/files/test_upload.py`.
- [X] T022 [P] [US1] Integration test (negative path — tenant isolation): non-member attempts upload-url request → 404 — `apps/api/tests/files/test_tenant_isolation.py`.
- [X] T023 [P] [US1] Integration test: pending (unconfirmed) upload does not appear in `GET /projects/{id}/files` listing (Edge Cases) — `apps/api/tests/files/test_upload.py`.

### Implementation for User Story 1

- [X] T024 [US1] Implement `apps/api/src/agenith/files/application/request_upload.py` — validates `file:upload` capability, validates size/type against `Settings` limits (T003) before calling `StoragePort`, builds storage key (T010), creates pending `FileAttachment` (T012), calls `presigned_upload_url` (T005) (depends on T005, T010, T011, T012).
- [X] T025 [US1] Implement `apps/api/src/agenith/files/application/confirm_upload.py` — sets `upload_confirmed_at`, re-validates actual size (depends on T012).
- [X] T026 [US1] Add `POST /projects/{project_id}/files/upload-url`, `POST /files/{file_id}/confirm-upload`, `GET /projects/{project_id}/files` routes per contracts/files-api.md, wired to T024/T025 (depends on T024, T025).

**Checkpoint**: User Story 1 independently functional — upload flow complete and tested.

---

## Phase 4: User Story 2 - Project member downloads a private attachment (Priority: P1) 🎯 MVP

**Goal**: Re-validated, short-lived presigned download URLs (FR-006, FR-007).

**Independent Test**: Request a download URL, confirm it works; revoke access, confirm next
request denied.

### Tests for User Story 2 ⚠️

- [X] T027 [P] [US2] Integration test: authorized member requests download URL → 200, fresh presigned URL with configured TTL — `apps/api/tests/files/test_download.py`.
- [X] T028 [P] [US2] Integration test (negative path — non-enumeration): non-member requests download URL → 404 — `apps/api/tests/files/test_tenant_isolation.py`.
- [X] T029 [P] [US2] Integration test (negative path — revocation, SC-001): member's Project access revoked (004) → next download-URL request → 404, no new URL issued — `apps/api/tests/files/test_download.py`.
- [X] T030 [P] [US2] Integration test (negative path — credential non-exposure, SC-003): every response in this test file (success and error) is scanned for `RUSTFS_ACCESS_KEY`/`RUSTFS_SECRET_KEY` values, none present — `apps/api/tests/files/test_credential_exposure.py`.

### Implementation for User Story 2

- [X] T031 [US2] Implement `apps/api/src/agenith/files/application/request_download.py` — validates `file:download` capability (re-checked fresh every call, no caching), calls `presigned_download_url` (T005) (depends on T005, T011, T012).
- [X] T032 [US2] Add `GET /files/{file_id}/download-url` route per contracts/files-api.md, wired to T031 (depends on T031).

**Checkpoint**: User Stories 1 AND 2 independently functional — MVP reached (core upload/download
security model complete and tested).

---

## Phase 5: User Story 3 - Project member deletes an attachment (Priority: P2)

**Goal**: Immediate soft-delete, delayed purge (FR-008, FR-009).

**Independent Test**: Delete a file, confirm immediately non-downloadable; confirm purge behavior
matches the retention policy.

### Tests for User Story 3 ⚠️

- [X] T033 [P] [US3] Integration test: delete a file → 200, immediately absent from listings and download-url requests → 404 — `apps/api/tests/files/test_delete_retention.py`.
- [X] T034 [P] [US3] Integration test: `list_purge_eligible()` returns only files with `deleted_at` older than the retention window — `apps/api/tests/files/test_delete_retention.py`.
- [X] T035 [P] [US3] Integration test: `purge_expired.py` calls `StoragePort.delete` for eligible files and sets `purged_at`, leaves recently-deleted (within window) files untouched — `apps/api/tests/files/test_delete_retention.py`.
- [X] T036 [P] [US3] Integration test (negative path): user without delete capability attempts delete → 403 — `apps/api/tests/files/test_delete_retention.py`.

### Implementation for User Story 3

- [X] T037 [US3] Implement `apps/api/src/agenith/files/application/delete_file.py` — validates `file:delete` capability, sets `deleted_at`/`deleted_by` immediately, no synchronous storage call (depends on T011, T012).
- [X] T038 [US3] Implement `apps/api/src/agenith/files/application/purge_expired.py` — queries `list_purge_eligible()` (T012), calls `StoragePort.delete` (T005) for each, sets `purged_at` (research.md Decision 4) (depends on T005, T012).
- [X] T039 [US3] Add `DELETE /files/{file_id}` route per contracts/files-api.md, wired to T037 (depends on T037).

**Checkpoint**: All 3 user stories independently functional — full Files & Storage feature
complete and tested.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories.

- [X] T040 Run `ruff check` and `mypy` across `storage`/`files` modules, fix findings.
- [X] T041 Run quickstart.md validation end-to-end against `make dev-up` (all 3 scenario groups, against real RustFS).
      Re-run as `scripts/validate/check_008_files.py`, including a *real* `PUT`/`GET` round-trip
      against RustFS through the presigned URLs (not just the API's bookkeeping) — 15/15 checks
      pass. Found and fixed one real, severe defect first: `RUSTFS_BUCKET` was never provisioned
      anywhere — not in any `docker-compose*.yml`, not in `scripts/dev-up.sh`, not in the storage
      adapter. `001`'s `S3StorageAdapter.ping()` explicitly deferred "bucket lifecycle" to this
      feature (see its comment), but 008 never actually implemented it — every presigned
      upload/download URL 404'd with RustFS's `NoSuchBucket` against a freshly provisioned
      instance, meaning file upload/download had never worked end-to-end in this environment.
      Fixed with an idempotent `S3StorageAdapter.ensure_bucket()` (head-then-create,
      `BucketAlreadyOwnedByYou`/`BucketAlreadyExists` treated as success, anything else
      propagates) called once at API startup in `main.py`'s lifespan, alongside the existing
      idempotent bootstrap-admin call. 4 new unit tests in `apps/api/tests/storage/test_s3_adapter.py`.
- [X] T042 [P] Document `purge_expired.py`'s invocation mechanism (manual/ops-triggered vs. future scheduled-job feature) in `docs/architecture/` — no scheduling infrastructure exists yet in this codebase (research.md Decision 4); this task records the operational gap explicitly rather than leaving it undocumented.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories (extended StoragePort,
  table, capability extension every story's routes call).
- **User Stories (Phase 3–5)**: All depend on Foundational completion.
  - US1 (Phase 3) has no dependency on other stories — the entry point.
  - US2 (Phase 4) depends on a confirmed file existing (US1) to download.
  - US3 (Phase 5) depends on a confirmed file existing (US1) to delete.
- **Polish (Phase 6)**: Depends on all 3 user stories being complete.

### Within Each User Story

- Tests MUST be written and FAIL before implementation.
- Domain/repository (Foundational) before application services.
- Application services before routes.
- Story complete before moving to next priority.

### Parallel opportunities

- Foundational domain tasks (T008–T010) run in parallel.
- All [P]-marked test tasks within a user story phase run in parallel.
- US2 and US3 can be staffed in parallel once US1 provides a confirmed file fixture.

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories).
3. Complete Phase 3: User Story 1 (upload).
4. Complete Phase 4: User Story 2 (download, re-validated/short-lived) — together these deliver the
   secure upload/download core, this feature's primary value and its central security guarantee.
5. **STOP and VALIDATE**: quickstart.md scenarios 1–2 pass independently.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → test independently (upload flow).
3. US2 → test independently (secure download) — MVP reached.
4. US3 → test independently (delete/retention) — full feature complete.
