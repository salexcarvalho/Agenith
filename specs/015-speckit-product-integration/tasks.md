# Tasks: SpecKit Product Integration

**Input**: Design documents from `/specs/015-speckit-product-integration/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/speckit-integration-api.md](contracts/speckit-integration-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 11 scenarios (approved-content-only
inclusion, snapshot immutability, draft-suggestion explicit acceptance, drafting-assistance failure
resilience, mandatory policy-check-before-export, export-approval-produces-artifact,
export-rejection-produces-nothing, export traceability, historical export immutability, no
autonomous-implementation surface, tenant isolation). Not optional.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P2/P1/P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

One new backend module: `apps/api/src/agenith/speckit/{api,application,domain,infrastructure}/`.
Tests in `apps/api/tests/speckit/`. One new frontend feature directory:
`apps/web/src/features/speckit/`. Calls 012 (agent runs) and 013 (`check_policy()`) as external
consumers — neither module is modified.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New module skeleton.

- [X] T001 [P] Create module skeleton `apps/api/src/agenith/speckit/{api,application,domain,infrastructure}/__init__.py`.
- [X] T002 [P] Create test directory `apps/api/tests/speckit/__init__.py`.
- [X] T003 [P] Create frontend feature directory `apps/web/src/features/speckit/` with `i18n/messages.ts` scaffold.

**Checkpoint**: Module trees exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, snapshot helper, and extended capability matrix every user story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [X] T004 Define SQLAlchemy ORM models for `SpecKitContext`, `SpecKitDraftSuggestion`, `SpecKitExport` in `apps/api/src/agenith/speckit/infrastructure/models.py` per data-model.md — `content_snapshot`/`export_content` write-once (no update method in repository).
- [X] T005 Generate the Alembic migration `apps/api/migrations/versions/<rev>_speckit_tables.py` creating all 3 tables from T004 (depends on T004).
- [X] T006 [P] Implement `apps/api/src/agenith/speckit/domain/snapshot.py` — the single denormalization helper used by both context assembly and export finalization (research.md Decision 2, FR-003/FR-013).
- [X] T007 [P] Implement `apps/api/src/agenith/speckit/domain/entities.py` (dataclasses) and `apps/api/src/agenith/speckit/domain/errors.py` (`ContentNotApproved`, `ExportNotApproved`, `ContextAlreadySubmitted`), framework-free (Constitution VII).
- [X] T008 Extend `apps/api/src/agenith/memberships/domain/capability_matrix.py` (004, following 006-014's precedent) with `speckit:context:manage`, `speckit:export:request` capabilities — additive only.
- [X] T009 Implement `apps/api/src/agenith/speckit/infrastructure/repository.py` — CRUD for all 3 entities, no update method for `content_snapshot`/`export_content` fields (structural immutability, depends on T004).

### Foundational tests

- [X] T010 [P] Code-structure test in `apps/api/tests/speckit/test_immutability.py` — confirms no update method exists for `SpecKitContext.content_snapshot` or `SpecKitExport.export_content` in the repository layer (FR-003, FR-013, CHK005).
- [X] T011 [P] Unit tests for capability matrix extension in `apps/api/tests/speckit/test_capabilities.py`.
- [X] T012 Migration test in `apps/api/tests/test_migrations.py` (extends 002-014's pattern) asserting all 3 tables exist with correct constraints, downgrade cleanly reverses (depends on T005).

**Checkpoint**: Foundation ready — snapshot helper, structural immutability, and capability
extension testable in isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Authorized member builds spec-ready context from approved project state (Priority: P1) 🎯 MVP

**Goal**: Context assembly restricted to approved content, snapshot guarantee (FR-001–FR-003).

**Independent Test**: Select approved Ideas/Tasks, confirm assembled context matches selection;
attempt non-approved inclusion, confirm excluded/rejected.

### Tests for User Story 1 ⚠️

- [X] T013 [P] [US1] Integration test: assemble context from approved Ideas/Tasks → 201, content matches selection (FR-001) — `apps/api/tests/speckit/test_build_context.py`.
- [X] T014 [P] [US1] Integration test (negative path): include a non-approved Idea → 400 `content_not_approved` (FR-002, SC-001) — `apps/api/tests/speckit/test_build_context.py`.
- [X] T015 [P] [US1] Integration test: modify source Idea after context assembly, re-fetch context → unchanged (FR-003) — `apps/api/tests/speckit/test_build_context.py`.
- [X] T016 [P] [US1] Integration test (negative path — tenant isolation): non-member context access → 404 (FR-015) — `apps/api/tests/speckit/test_tenant_isolation.py`.

### Implementation for User Story 1

- [X] T017 [US1] Implement `apps/api/src/agenith/speckit/application/build_context.py` — validates approved state per 006/007, calls T006's snapshot helper (depends on T006, T009).
- [X] T018 [US1] Implement API routes (POST/GET context) in `apps/api/src/agenith/speckit/api/routes.py`, wired to `get_current_session` + capability checks (depends on T017, T008).
- [X] T019 [P] [US1] Implement `apps/web/src/features/speckit/ContextBuilder.tsx`.

**Checkpoint**: Context assembly independently functional and testable.

---

## Phase 4: User Story 3 - Authorized approver approves and finalizes an export (Priority: P1)

**Goal**: Mandatory 013 policy-check gate, approval-driven finalization, traceability
(FR-007–FR-011).

**Independent Test**: Submit context for export, confirm blocked pending approval; approve, confirm
finalized export; reject, confirm none produced.

### Tests for User Story 3 ⚠️

- [X] T020 [P] [US3] Integration test: request export → 202, `ApprovalRequest` created via 013's `check_policy` (FR-007, FR-008) — `apps/api/tests/speckit/test_export.py`.
- [X] T021 [P] [US3] Code-structure test in `apps/api/tests/speckit/test_export_gate.py` — confirms every export-creation code path calls `check_policy()`, no bypass exists (FR-007, SC-002, CHK001).
- [X] T022 [P] [US3] Integration test: approve pending request (013) → finalized `SpecKitExport` produced, matching original context snapshot even if source data changed since (FR-009, Edge Cases) — `apps/api/tests/speckit/test_export.py`.
- [X] T023 [P] [US3] Integration test: reject pending request → no export produced, context remains available for resubmission (FR-010) — `apps/api/tests/speckit/test_export.py`.
- [X] T024 [P] [US3] Integration test: finalized export links to its authorizing `approval_request_id` (FR-011) — `apps/api/tests/speckit/test_export.py`.
- [X] T025 [P] [US3] Integration test (negative path): amend a context already submitted for export → rejected `ContextAlreadySubmitted` (Edge Cases, CHK006) — `apps/api/tests/speckit/test_build_context.py`.

### Implementation for User Story 3

- [X] T026 [US3] Implement `apps/api/src/agenith/speckit/application/request_export.py` — calls 013's `check_policy(risk_class=INTERNAL_WRITE, ...)`, marks context as submitted (blocking further amendment, Edge Cases) (depends on T009, T006).
- [X] T027 [US3] Implement `apps/api/src/agenith/speckit/application/finalize_export.py` — invoked on 013 approval (via callback/webhook/poll, plan-level detail), writes the immutable `SpecKitExport` from the submitted context's snapshot (depends on T006, T009).
- [X] T028 [US3] Implement API route (POST export) in `apps/api/src/agenith/speckit/api/routes.py` (depends on T026, T018).
- [X] T029 [P] [US3] Implement `apps/web/src/features/speckit/ExportReview.tsx`.

**Checkpoint**: Export approval gate independently functional and testable, layered on Phase 3's
context foundation.

---

## Phase 5: User Story 2 - Authorized member requests AI drafting assistance on the context (Priority: P2)

**Goal**: Agent-assisted drafting with explicit acceptance, failure resilience (FR-004–FR-006).

**Independent Test**: Request assistance, confirm suggestion requires explicit accept; decline,
confirm unchanged; simulate failure, confirm export still possible.

### Tests for User Story 2 ⚠️

- [X] T030 [P] [US2] Integration test: request draft assistance → 201, agent run executes at GENERATE risk class (FR-004) — `apps/api/tests/speckit/test_draft_assistance.py`.
- [X] T031 [P] [US2] Integration test: accept suggestion → context content amended; decline → unchanged (FR-005, SC-003) — `apps/api/tests/speckit/test_draft_assistance.py`.
- [X] T032 [P] [US2] Integration test: simulated gateway (011) failure during assistance request → context unaffected, export still submittable with member-authored content (FR-006) — `apps/api/tests/speckit/test_draft_assistance.py`.

### Implementation for User Story 2

- [X] T033 [US2] Implement `apps/api/src/agenith/speckit/application/request_draft_assistance.py` — triggers a 012 agent run at GENERATE risk class (depends on T009).
- [X] T034 [US2] Implement `apps/api/src/agenith/speckit/application/accept_draft_suggestion.py` — amends `content_snapshot` (pre-export composition, per FR-003's clarification) or marks declined (depends on T009, T017).
- [X] T035 [US2] Implement API routes (POST draft-assistance, POST decide) in `apps/api/src/agenith/speckit/api/routes.py` (depends on T033, T034, T028).
- [X] T036 [P] [US2] Implement `apps/web/src/features/speckit/DraftAssistancePanel.tsx`.

**Checkpoint**: Draft assistance independently functional and testable.

---

## Phase 6: User Story 4 - Authorized member reviews export version history (Priority: P3)

**Goal**: Browsable, immutable export history (FR-012–FR-013).

**Independent Test**: Produce two exports, confirm both separately retrievable and byte-identical
across repeated retrieval.

### Tests for User Story 4 ⚠️

- [X] T037 [P] [US4] Integration test: multiple exports listed with distinct version labels/creation times (FR-012) — `apps/api/tests/speckit/test_export_history.py`.
- [X] T038 [P] [US4] Integration test: repeated retrieval of the same export returns byte-identical content (FR-013, SC-004) — `apps/api/tests/speckit/test_export_history.py`.

### Implementation for User Story 4

- [X] T039 [US4] Implement `apps/api/src/agenith/speckit/application/get_export_history.py` (depends on T009).
- [X] T040 [US4] Implement API routes (GET export list/detail) in `apps/api/src/agenith/speckit/api/routes.py` (depends on T039, T028).
- [X] T041 [P] [US4] Implement `apps/web/src/features/speckit/ExportHistory.tsx`.

**Checkpoint**: Export history independently functional and testable.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T042 [P] Add pt-BR/en-US translation keys for all speckit UI strings in `apps/web/src/features/speckit/i18n/messages.ts` (Constitution XIII).
- [X] T043 [P] Code-structure test confirming zero references to Claude Code execution, `/speckit.tasks`, or any implementation-triggering mechanism anywhere in `apps/api/src/agenith/speckit/` (FR-014, SC-005) — `apps/api/tests/speckit/test_no_autonomous_implementation.py`.
- [X] T044 Full quickstart.md validation run (all 4 scenarios) against a local environment.
      Re-run as `scripts/validate/check_015_speckit.py`; 16/16 checks pass, 1 declared skip
      (accepting/declining a real draft suggestion requires a live AI provider round-trip; the
      "unavailable" degradation itself — FR-006 — is verified for real). Context immutability,
      approved-only content gating, the export approval gate (both approve and reject paths via
      013's real decision endpoint), and version-history immutability across repeated reads all
      pass against a live stack. Also stripped a stale `/api/` prefix from two examples. No
      defects found.
- [X] T045 [P] API documentation review: confirm `contracts/speckit-integration-api.md` matches final route implementations exactly.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US3, gates export on Phase 3's
  contexts) → Phase 5 (US2, layers drafting assistance onto Phase 3's contexts, independent of
  Phase 4) → Phase 6 (US4, browses Phase 4's exports) → Phase 7 (Polish).
- US3 (P1) is sequenced before US2 (P2) despite US2's lower number, matching spec.md's own priority
  ordering (US1=P1, US3=P1, US2=P2, US4=P3) — export approval is core; drafting assistance is a
  refinement Story 3 does not depend on.

## Parallel Execution Examples

- Within Phase 2: T006, T007 in parallel (different files) after T004/T005 land.
- Within Phase 3: T013-T016 (all test files) in parallel.
- Within Phase 4: T020-T025 (all test files) in parallel.
- Within Phase 5: T030-T032 (all test files) in parallel.
- Phase 5 (US2) MAY proceed in parallel with Phase 4 (US3) once Phase 3 is complete, since neither
  depends on the other's implementation.

## Suggested MVP Scope

User Story 1 + User Story 3 (Phases 3-4) together: assemble approved context, gate final export
through 013's approval engine. This is the smallest complete, safety-critical slice — drafting
assistance (Story 2) and version history browsing (Story 4) are valuable refinements, not required
for the feature's core governance guarantee to hold.
