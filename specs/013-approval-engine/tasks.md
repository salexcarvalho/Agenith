# Tasks: Approval Engine

**Input**: Design documents from `/specs/013-approval-engine/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/approval-engine-api.md](contracts/approval-engine-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 10 scenarios (fail-closed floor
enforcement, fail-closed default, policy-check outcome correctness, blocking semantics,
self-approval rejection, single-decision finalization + N-approval schema, rationale + audit
requirement, cancellation hook, non-retroactive policy change, tenant isolation). Not optional.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P1/P1/P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

One new backend module: `apps/api/src/agenith/approvals/{api,application,domain,infrastructure}/`.
Tests in `apps/api/tests/approvals/`. One new frontend feature directory:
`apps/web/src/features/approvals/`. Fully decoupled from `agents` (012) per research.md Decision 2.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New module skeleton.

- [X] T001 [P] Create module skeleton `apps/api/src/agenith/approvals/{api,application,domain,infrastructure}/__init__.py`.
- [X] T002 [P] Create test directory `apps/api/tests/approvals/__init__.py`.
- [X] T003 [P] Create frontend feature directory `apps/web/src/features/approvals/` with `i18n/messages.ts` scaffold.

**Checkpoint**: Module trees exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, policy matrix, eligible-approver resolution (including escalation), and
extended capability matrix every user story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [X] T004 Define SQLAlchemy ORM models for `ApprovalPolicy`, `ApprovalRequest`, `ApprovalDecision` in `apps/api/src/agenith/approvals/infrastructure/models.py` per data-model.md, including the `(scope_type, scope_id, risk_class)` unique constraint on policy.
- [X] T005 Generate the Alembic migration `apps/api/migrations/versions/<rev>_approvals_tables.py` creating all 3 tables from T004 (depends on T004).
- [X] T006 [P] Implement `apps/api/src/agenith/approvals/domain/policy_matrix.py` — the 4×6 default-outcome table (FR-004) and the DESTRUCTIVE/SECURITY_SENSITIVE floor check (FR-003, research.md Decision 1).
- [X] T007 [P] Implement `apps/api/src/agenith/approvals/domain/entities.py` (dataclasses) and `apps/api/src/agenith/approvals/domain/errors.py` (`PolicyFloorViolation`, `SelfApprovalRejected`, `RequestNotPending`), framework-free (Constitution VII).
- [X] T008 Extend `apps/api/src/agenith/memberships/domain/capability_matrix.py` (004, following 006-012's precedent) with `approval:policy:manage`, `approval:decide` capabilities — additive only.
- [X] T009 Implement `apps/api/src/agenith/approvals/infrastructure/repository.py` — CRUD for all 3 entities (depends on T004).
- [X] T010 Implement `apps/api/src/agenith/approvals/application/resolve_eligible_approvers.py` — queries 004's `ProjectMembership.approver`/PROJECT_MANAGER, excludes `initiating_actor_id` (FR-008), and implements the Workspace-OWNER/ADMIN-then-Organization-OWNER escalation when the exclusion yields zero eligible approvers (FR-007, human-confirmed deadlock resolution) (depends on T009).

### Foundational tests

- [X] T011 [P] Unit tests for `policy_matrix.py` in `apps/api/tests/approvals/test_policy_matrix.py` — all 6 risk classes have a defined default, DESTRUCTIVE/SECURITY_SENSITIVE floor rejects AUTO/SUPERVISED (FR-003, FR-004, CHK001, CHK002).
- [X] T012 [P] Unit tests for `resolve_eligible_approvers.py` in `apps/api/tests/approvals/test_eligible_approvers.py` — standard resolution, self-approval exclusion, and the Workspace/Organization escalation path when the sole PROJECT_MANAGER is the initiator (FR-007, FR-008, CHK004).
- [X] T013 [P] Unit tests for capability matrix extension in `apps/api/tests/approvals/test_capabilities.py`.
- [X] T014 Migration test in `apps/api/tests/test_migrations.py` (extends 002-012's pattern) asserting all 3 tables exist with correct constraints, downgrade cleanly reverses (depends on T005).

**Checkpoint**: Foundation ready — policy matrix, eligible-approver resolution (with escalation),
and capability extension testable in isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Administrator configures an autonomy policy for a risk class (Priority: P1) 🎯 MVP

**Goal**: Policy CRUD with fail-closed floor and default (FR-001–FR-004).

**Independent Test**: Set a policy, confirm stored; attempt an invalid floor configuration, confirm
rejected; confirm unset risk class defaults correctly.

### Tests for User Story 1 ⚠️

- [X] T015 [P] [US1] Integration test: set policy for a risk class → 200, persisted (FR-002) — `apps/api/tests/approvals/test_set_policy.py`.
- [X] T016 [P] [US1] Integration test (negative path): set AUTO for DESTRUCTIVE → 400 `policy_floor_violation` (FR-003, SC-001) — `apps/api/tests/approvals/test_set_policy.py`.
- [X] T017 [P] [US1] Integration test: unconfigured risk class → correct fail-closed default returned (FR-004) — `apps/api/tests/approvals/test_get_policy.py`.
- [X] T018 [P] [US1] Integration test (negative path): non-administrator set-policy attempt → 403 — `apps/api/tests/approvals/test_tenant_isolation.py`.

### Implementation for User Story 1

- [X] T019 [US1] Implement `apps/api/src/agenith/approvals/application/set_policy.py` — validates FR-003's floor before writing (depends on T006, T009).
- [X] T020 [US1] Implement `apps/api/src/agenith/approvals/application/get_policy.py` — merges stored rows with T006's defaults (depends on T006, T009).
- [X] T021 [US1] Implement API routes (PUT/GET policy) in `apps/api/src/agenith/approvals/api/routes.py`, wired to `get_current_session` + capability checks (depends on T019, T020, T008).
- [X] T022 [P] [US1] Implement `apps/web/src/features/approvals/PolicyConfigPanel.tsx`.

**Checkpoint**: Policy configuration independently functional and testable.

---

## Phase 4: User Story 2 - An action creates an approval request per resolved policy (Priority: P1)

**Goal**: `check_policy()` consultable function with all 4 outcomes (FR-005–FR-006).

**Independent Test**: Invoke policy-check against each autonomy level, confirm documented outcome.

### Tests for User Story 2 ⚠️

- [X] T023 [P] [US2] Integration test: AUTO → `proceed`, no request created (FR-005 scenario 1) — `apps/api/tests/approvals/test_check_policy.py`.
- [X] T024 [P] [US2] Integration test: SUPERVISED → `proceed_with_log`, log entry recorded (FR-005 scenario 2) — `apps/api/tests/approvals/test_check_policy.py`.
- [X] T025 [P] [US2] Integration test: HUMAN_REQUIRED → `blocked_pending_approval`, `ApprovalRequest` created in `pending` (FR-006, SC-002) — `apps/api/tests/approvals/test_check_policy.py`.
- [X] T026 [P] [US2] Integration test: READ_ONLY → `blocked_unconditionally`, no request created (FR-005 scenario 4) — `apps/api/tests/approvals/test_check_policy.py`.

### Implementation for User Story 2

- [X] T027 [US2] Implement `apps/api/src/agenith/approvals/application/check_policy.py` — the consultable function, decoupled from `agents` (research.md Decision 2) (depends on T020, T009).
- [X] T028 [US2] Implement internal-trigger API route (POST internal/approvals/check) in `apps/api/src/agenith/approvals/api/routes.py` (depends on T027, T021).

**Checkpoint**: Policy-check independently functional and testable, layered on Phase 3's policy
configuration.

---

## Phase 5: User Story 3 - Eligible approver reviews and decides a pending request (Priority: P1)

**Goal**: Decision lifecycle with self-approval rejection, escalation, rationale/audit
(FR-007–FR-011).

**Independent Test**: Approve/reject a pending request with rationale, confirm terminal state and
caller signal; attempt self-approval, confirm rejected.

### Tests for User Story 3 ⚠️

- [X] T029 [P] [US3] Integration test: eligible approver approves with rationale → 201, request `approved` (FR-010, FR-011, SC-004) — `apps/api/tests/approvals/test_decide_request.py`.
- [X] T030 [P] [US3] Integration test: eligible approver rejects with rationale → request `rejected` — `apps/api/tests/approvals/test_decide_request.py`.
- [X] T031 [P] [US3] Integration test (negative path): self-approval attempt → 403 `self_approval_rejected` (FR-008, SC-003) — `apps/api/tests/approvals/test_decide_request.py`.
- [X] T032 [P] [US3] Integration test (negative path): decision without rationale → 400 (FR-010) — `apps/api/tests/approvals/test_decide_request.py`.
- [X] T033 [P] [US3] Integration test (negative path): non-eligible member decision attempt → 403 (FR-007) — `apps/api/tests/approvals/test_tenant_isolation.py`.
- [X] T034 [P] [US3] Integration test: escalated decision (sole-PROJECT_MANAGER-is-initiator case) succeeds via Workspace OWNER (CHK004 scenario) — `apps/api/tests/approvals/test_decide_request.py`.

### Implementation for User Story 3

- [X] T035 [US3] Implement `apps/api/src/agenith/approvals/application/decide_request.py` — validates eligibility via T010, rejects self-approval/empty-rationale/already-terminal, writes `ApprovalDecision`, updates request status, writes audit entry (depends on T010, T009).
- [X] T036 [US3] Implement API routes (GET requests list/detail, POST decisions) in `apps/api/src/agenith/approvals/api/routes.py` (depends on T035, T028).
- [X] T037 [P] [US3] Implement `apps/web/src/features/approvals/ApprovalInbox.tsx`.

**Checkpoint**: Decision lifecycle independently functional and testable.

---

## Phase 6: User Story 4 - Data model supports future N-approval quorum without redesign (Priority: P3)

**Goal**: Schema verification, cancellation hook, non-retroactive policy change (FR-009, FR-012–FR-013).

**Independent Test**: Inspect schema for N-approval readiness; verify cancellation and
non-retroactivity behaviors.

### Tests for User Story 4 ⚠️

- [X] T038 [P] [US4] Schema test confirming a second `ApprovalDecision` row against the same `request_id` is valid without migration (FR-009, User Story 4 scenario 1) — `apps/api/tests/approvals/test_schema_n_approval_ready.py`.
- [X] T039 [P] [US4] Integration test: cancelling a request's originating action transitions it to `cancelled`, not left pending (FR-012) — `apps/api/tests/approvals/test_cancel_request.py`.
- [X] T040 [P] [US4] Integration test: changing a policy after a request exists does not alter that request's already-resolved outcome (FR-013) — `apps/api/tests/approvals/test_set_policy.py`.

### Implementation for User Story 4

- [X] T041 [US4] Implement `apps/api/src/agenith/approvals/application/cancel_request.py` (depends on T009).
- [X] T042 [US4] Implement API route (POST cancel) in `apps/api/src/agenith/approvals/api/routes.py` (depends on T041, T036).

**Checkpoint**: N-approval schema readiness and cancellation independently verified.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T043 [P] Add pt-BR/en-US translation keys for policy/inbox UI strings in `apps/web/src/features/approvals/i18n/messages.ts` (Constitution XIII).
- [X] T044 Full quickstart.md validation run (all 4 scenarios) against a local environment.
      Re-run as `scripts/validate/check_013_approvals.py`; 25/25 checks pass. Found and fixed one
      real defect plus one doc bug: (1) `POST /internal/approvals/check` crashed with a raw 500
      on an unrecognized `risk_class` (`RiskClass(body.risk_class)` raised an unhandled
      `ValueError`, unlike `set_policy_route` which already guarded this) — this endpoint is also
      called internally by other modules on every risk-gated action, so a malformed value could
      crash a real caller instead of failing cleanly; fixed with a 400 `invalid_risk_class`, regression
      test in `test_check_policy.py`. (2) quickstart.md's Scenario 2 step 4 said "Configure
      READ_ONLY for a risk class" — `READ_ONLY` is actually an `AutonomyLevel` (a hard ceiling),
      not a `RiskClass`; the wording conflated the two and, taken literally, is what triggered
      defect (1). Fixed the wording. Also stripped a stale `/api/` prefix from one example. The
      Prerequisites section already names `ProjectMembership.approver = true` as a precondition;
      the harness now actually grants it via 004's `PATCH /projects/{id}/members/{user_id}`
      rather than assuming it.
- [X] T045 [P] API documentation review: confirm `contracts/approval-engine-api.md` matches final route implementations exactly.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, checks Phase 3's policies) →
  Phase 5 (US3, decides Phase 4's requests) → Phase 6 (US4, schema/cancellation on Phase 5's model)
  → Phase 7 (Polish).
- US1→US2→US3 form a strict data-dependency chain (policy → check → decide), matching 011's
  US1→US2→US3→US4 chain shape.

## Parallel Execution Examples

- Within Phase 2: T006, T007 in parallel (different files) after T004/T005 land.
- Within Phase 3: T015-T018 (all test files) in parallel.
- Within Phase 4: T023-T026 (all test files) in parallel.
- Within Phase 5: T029-T034 (all test files) in parallel.

## Suggested MVP Scope

User Story 1 + User Story 2 + User Story 3 (Phases 3-5) together: configure a policy, check it,
decide a resulting request. This is the smallest complete governance loop — any one story alone is
incomplete (a policy no one checks, or a check with no way to ever resolve a blocked request).
