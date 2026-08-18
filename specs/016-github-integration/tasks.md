# Tasks: GitHub Integration

**Input**: Design documents from `/specs/016-github-integration/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/github-integration-api.md](contracts/github-integration-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 11 scenarios (credential non-exposure,
no-repository rejection, draft-assistance failure resilience, mandatory policy-check-before-
creation, approval-gated creation success, rejection produces no call, clean failure on GitHub
error, duplicate prevention, revoked-credential clean failure, tenant isolation, audit
completeness). Not optional.

**Organization**: Tasks grouped by user story (US1–US3, per spec.md priorities P1/P2/P1).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3, or blank for Setup/Foundational/Polish

## Path Conventions

One new backend submodule: `apps/api/src/agenith/integrations/github/{api,application,domain,infrastructure}/`.
Tests in `apps/api/tests/integrations/github/`. One new frontend feature directory:
`apps/web/src/features/integrations/github/`. Extends 007's `TaskGithubRef` table additively. Calls
012 (drafting) and 013 (`check_policy`) as external consumers.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New submodule skeleton.

- [X] T001 [P] Create module skeleton `apps/api/src/agenith/integrations/github/{api,application,domain,infrastructure}/__init__.py`.
- [X] T002 [P] Create test directory `apps/api/tests/integrations/github/__init__.py`.
- [X] T003 [P] Create frontend feature directory `apps/web/src/features/integrations/github/` with `i18n/messages.ts` scaffold.

**Checkpoint**: Module trees exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, GitHub adapter, and extended capability matrix every user story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–5.

- [X] T004 Define SQLAlchemy ORM models for `GithubConnection`, `GithubRepositoryLink` in `apps/api/src/agenith/integrations/github/infrastructure/models.py`, and additive columns (`external_id`, `external_url`, `status`, `approval_request_id`, `repository_link_id`) on 007's existing `TaskGithubRef` model, per data-model.md.
- [X] T005 Generate the Alembic migration `apps/api/migrations/versions/<rev>_github_integration_tables.py` creating the 2 new tables and altering `TaskGithubRef` from T004 (depends on T004).
- [X] T006 [P] Implement `apps/api/src/agenith/integrations/github/domain/github_client.py` — `httpx`-based REST adapter (create issue, get issue, list repositories), isolates all GitHub-specific request/response shape (Constitution VII, research.md Decision 1).
- [X] T007 [P] Implement `apps/api/src/agenith/integrations/github/domain/entities.py` (dataclasses) and `errors.py` (`NoRepositoryLinked`, `DuplicateIssueLink`, `GithubCallFailed`, `NoActiveConnection`), framework-free.
- [X] T008 Extend `apps/api/src/agenith/memberships/domain/capability_matrix.py` (004, following 006-015's precedent) with `integrations:github:connect`, `integrations:github:link`, `integrations:github:create_issue` capabilities — additive only.
- [X] T009 Implement `apps/api/src/agenith/integrations/github/infrastructure/repository.py` — CRUD for connection/link, `get_active_task_github_ref(task_id)` (returns null if none, per FR-012's clarified eligibility rule) (depends on T004).

### Foundational tests

- [X] T010 [P] Unit tests for `github_client.py` in `apps/api/tests/integrations/github/test_github_client.py` — mocked HTTP responses, normalized create/get/list shapes (research.md Decision 1).
- [X] T011 [P] Unit tests for capability matrix extension in `apps/api/tests/integrations/github/test_capabilities.py`.
- [X] T012 Migration test in `apps/api/tests/test_migrations.py` (extends 002-015's pattern) asserting the 2 new tables and `TaskGithubRef`'s new columns exist with correct constraints, downgrade cleanly reverses (depends on T005).

**Checkpoint**: Foundation ready — GitHub adapter, capability extension, and repository testable in
isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Organization owner connects a GitHub account and selects repositories (Priority: P1) 🎯 MVP

**Goal**: Connection with non-exposure, repository linking, no-repository rejection
(FR-001–FR-004).

**Independent Test**: Connect a credential (masked-only responses), link a repository, confirm
draft/create rejected without a link.

### Tests for User Story 1 ⚠️

- [X] T013 [P] [US1] Integration test: connect credential → 201, masked response only (FR-001, FR-002, SC-002) — `apps/api/tests/integrations/github/test_connection.py`.
- [X] T014 [P] [US1] Integration test (negative path): non-OWNER connect attempt → 403 (User Story 1 scenario 3) — `apps/api/tests/integrations/github/test_connection.py`.
- [X] T015 [P] [US1] Integration test: link repository → 201, eligible as issue target (FR-003) — `apps/api/tests/integrations/github/test_repository_link.py`.
- [X] T016 [P] [US1] Integration test (negative path): draft/create against unlinked Project → 400 `no_repository_linked` (FR-004) — `apps/api/tests/integrations/github/test_repository_link.py`.
- [X] T017 [P] [US1] Integration test (negative path — tenant isolation): non-member connection/link access → 404 (FR-016) — `apps/api/tests/integrations/github/test_tenant_isolation.py`.
- [X] T018 [P] [US1] Integration test: every connect/link action produces an audit entry (FR-017, SC-005) — `apps/api/tests/integrations/github/test_audit_trail.py`.

### Implementation for User Story 1

- [X] T019 [US1] Implement `apps/api/src/agenith/integrations/github/application/connect_account.py` — encrypts via 010's shared `encryption.py` (research.md Decision 2), writes audit entry (depends on T009).
- [X] T020 [US1] Implement `apps/api/src/agenith/integrations/github/application/link_repository.py` — validates active connection exists (depends on T009).
- [X] T021 [US1] Implement API routes (POST/DELETE connection, POST/GET repositories) in `apps/api/src/agenith/integrations/github/api/routes.py`, wired to `get_current_session` + capability checks (depends on T019, T020, T008).
- [X] T022 [P] [US1] Implement `apps/web/src/features/integrations/github/ConnectionPanel.tsx` and `RepositoryLinkSelector.tsx`.

**Checkpoint**: Connection and repository linking independently functional and testable.

---

## Phase 4: User Story 3 - Authorized member creates a GitHub issue after required approval (Priority: P1)

**Goal**: Approval-gated, atomic-on-failure issue creation with duplicate prevention
(FR-008–FR-013, FR-015).

**Independent Test**: Submit for creation, confirm blocked pending approval; approve, confirm
issue created and linked; simulate failure, confirm zero partial state.

### Tests for User Story 3 ⚠️

- [X] T023 [P] [US3] Integration test: submit for creation → 202, `check_policy` called at EXTERNAL_WRITE, `ApprovalRequest` created (FR-008) — `apps/api/tests/integrations/github/test_create_issue.py`.
- [X] T024 [P] [US3] Code-structure test in `apps/api/tests/integrations/github/test_creation_gate.py` — confirms every issue-creation code path calls `check_policy()` before any GitHub API call, no bypass exists (FR-008, SC-001, CHK from plan).
- [X] T025 [P] [US3] Integration test: approve → GitHub API called (mocked), `TaskGithubRef` populated with external_id/url (FR-009) — `apps/api/tests/integrations/github/test_create_issue.py`.
- [X] T026 [P] [US3] Integration test: reject → no GitHub call made, draft remains editable (FR-010) — `apps/api/tests/integrations/github/test_create_issue.py`.
- [X] T027 [P] [US3] Integration test: mocked GitHub API failure after approval → no `TaskGithubRef` row written, Agenith state unchanged, retry eligible (FR-011, FR-012's clarified rule, SC-004, CHK001/CHK002/CHK004) — `apps/api/tests/integrations/github/test_create_issue.py`.
- [X] T028 [P] [US3] Integration test (negative path): second creation attempt against a Task with an existing `external_id`-populated ref → 400 `duplicate_issue_link` (FR-012, SC-003) — `apps/api/tests/integrations/github/test_create_issue.py`.
- [X] T029 [P] [US3] Integration test: creation against a revoked connection → clean failure, existing links remain readable (FR-015) — `apps/api/tests/integrations/github/test_connection.py`.
- [X] T030 [P] [US3] Integration test: `GET` issue status reflects current state, UI-layer source-of-truth indicator present (FR-013, FR-014) — `apps/api/tests/integrations/github/test_issue_status.py`.

### Implementation for User Story 3

- [X] T031 [US3] Implement `apps/api/src/agenith/integrations/github/application/create_issue.py` — implements research.md Decision 3's exact ordering (validate no duplicate → `check_policy()` → GitHub call → write row only on success) (depends on T006, T007, T009).
- [X] T032 [US3] Implement `apps/api/src/agenith/integrations/github/application/get_issue_status.py` (depends on T009, T006).
- [X] T033 [US3] Implement API routes (POST/GET issue) in `apps/api/src/agenith/integrations/github/api/routes.py` (depends on T031, T032, T021).
- [X] T034 [P] [US3] Implement `apps/web/src/features/integrations/github/IssueStatusBadge.tsx` — includes the "Agenith is source of truth" indicator (FR-013).

**Checkpoint**: Approval-gated issue creation independently functional and testable, layered on
Phase 3's connection/link foundation.

---

## Phase 5: User Story 2 - Authorized member drafts an issue from Agenith content with AI assistance (Priority: P2)

**Goal**: AI-assisted drafting with editable output, failure resilience (FR-005–FR-007).

**Independent Test**: Request assistance, confirm editable draft; simulate failure, confirm manual
entry still works.

### Tests for User Story 2 ⚠️

- [X] T035 [P] [US2] Integration test: request draft assistance → 201, agent run at GENERATE risk class (FR-005) — `apps/api/tests/integrations/github/test_draft.py`.
- [X] T036 [P] [US2] Integration test: drafted content freely editable before submission (FR-006) — `apps/api/tests/integrations/github/test_draft.py`.
- [X] T037 [P] [US2] Integration test: simulated gateway (011) failure → manual title/body entry still succeeds (FR-007) — `apps/api/tests/integrations/github/test_draft.py`.

### Implementation for User Story 2

- [X] T038 [US2] Implement `apps/api/src/agenith/integrations/github/application/request_issue_draft.py` — triggers a 012 agent run at GENERATE risk class (depends on T009).
- [X] T039 [US2] Implement API route (POST draft) in `apps/api/src/agenith/integrations/github/api/routes.py` (depends on T038, T033).
- [X] T040 [P] [US2] Implement `apps/web/src/features/integrations/github/IssueDraftReview.tsx`.

**Checkpoint**: Draft assistance independently functional and testable.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T041 [P] Add pt-BR/en-US translation keys for all github-integration UI strings in `apps/web/src/features/integrations/github/i18n/messages.ts` (Constitution XIII).
- [X] T042 Full quickstart.md validation run (all 3 scenarios) against a local environment.
      Re-run as `scripts/validate/check_016_github.py`; 11/11 HTTP-reachable checks pass
      (non-owner connect rejection, link-without-connection, draft/issue-creation blocked without
      a linked repository, empty-state reads). By explicit prior user decision (011), no real
      third-party calls are made from this harness — `connect_account` validates the token
      against GitHub for real with no local format-check path, so the entire happy path
      (connect → link → draft → create issue) is unreachable without a genuine GitHub token; all
      3 scenarios' live-call-dependent parts are `SKIP`ped with the reason recorded, not silently
      passed. Also stripped a stale `/api/` prefix from four examples.
- [X] T043 [P] API documentation review: confirm `contracts/github-integration-api.md` matches final route implementations exactly.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US3, gates creation on Phase 3's
  connection/link) → Phase 5 (US2, layers drafting assistance, independent of Phase 4) → Phase 6
  (Polish).
- US3 (P1) sequenced before US2 (P2), matching spec.md's own priority ordering, same shape as 015's
  US3-before-US2 sequencing.

## Parallel Execution Examples

- Within Phase 2: T006, T007 in parallel (different files) after T004/T005 land.
- Within Phase 3: T013-T018 (all test files) in parallel.
- Within Phase 4: T023-T030 (all test files) in parallel.
- Within Phase 5: T035-T037 (all test files) in parallel.
- Phase 5 (US2) MAY proceed in parallel with Phase 4 (US3) once Phase 3 is complete.

## Suggested MVP Scope

User Story 1 + User Story 3 (Phases 3-4) together: connect GitHub, link a repository, create an
approved issue with zero-corruption-on-failure guarantees. Drafting assistance (Story 2) is a
refinement — a member can always author title/body manually.
