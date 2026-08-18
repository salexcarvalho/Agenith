# Tasks: AI Gateway, Usage & Cost

**Input**: Design documents from `/specs/011-ai-gateway-usage-cost/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/ai-gateway-usage-api.md](contracts/ai-gateway-usage-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 9 scenarios (catalog-eligibility
enforcement, usage-record creation on success/failure, bounded retry, error normalization, cost
calculation with/without pricing, cost-estimate immutability under pricing change, usage-record
immutability, tenant isolation, cost-estimate labeling). Not optional.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P1/P2/P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

Extends the existing `apps/api/src/agenith/ai/{api,application,domain,infrastructure}/` module
(010). Tests in `apps/api/tests/ai/`. Extends `apps/web/src/features/ai-admin/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Extend existing module with new subdirectory.

- [X] T001 [P] Create `apps/api/src/agenith/ai/domain/adapters/__init__.py` (research.md Decision 2).
- [X] T002 [P] Create `apps/api/src/agenith/ai/infrastructure/http_client.py` scaffold — shared `httpx.AsyncClient` factory with configured timeouts.

**Checkpoint**: Extension points exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, adapter interface, and gateway orchestration skeleton every user story depends
on.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [X] T003 Extend SQLAlchemy ORM models in `apps/api/src/agenith/ai/infrastructure/models.py` — add `AiUsageRecord` (immutable, provider+model_id denormalized per data-model.md's decoupling note) and `AiPricingMetadata` (unique `(organization_id, provider, model_id)`).
- [X] T004 Generate the Alembic migration `apps/api/migrations/versions/<rev>_ai_usage_pricing_tables.py` creating both tables from T003 (depends on T003).
- [X] T005 [P] Define `ProviderAdapter` protocol in `apps/api/src/agenith/ai/domain/adapters/base.py` — normalized request/response shape (research.md Decision 2).
- [X] T006 [P] Implement `apps/api/src/agenith/ai/domain/adapters/openai_adapter.py`, `anthropic_adapter.py`, `google_adapter.py`, `nvidia_adapter.py` — each translates normalized request → provider HTTP call → normalized response, using T002's http_client (depends on T002, T005).
- [X] T007 [P] Implement `apps/api/src/agenith/ai/domain/errors.py` additions (`ModelNotEligible`, `ProviderCallFailed`) and `apps/api/src/agenith/ai/domain/entities.py` additions (AiUsageRecord, AiPricingMetadata dataclasses), framework-free (Constitution VII).
- [X] T008 Implement `apps/api/src/agenith/ai/domain/gateway.py` — orchestration: catalog-eligibility check (calls 010's `get_effective_catalog`), adapter dispatch, bounded retry loop (research.md Decision 1), usage-record creation exactly once per invocation that reaches a provider, exactly once per stream at completion (FR-006, research.md Decision 3) (depends on T005, T006, T007).
- [X] T009 Implement `apps/api/src/agenith/ai/infrastructure/repository.py` additions — `create_usage_record` (no update method exists, FR-014), `get_pricing(provider, model_id)`, pricing CRUD (depends on T003).

### Foundational tests

- [X] T010 [P] Unit tests for each adapter in `apps/api/tests/ai/test_adapters.py` — mocked HTTP responses, normalized shape verified per provider.
- [X] T011 [P] Unit tests for `gateway.py`'s retry loop in `apps/api/tests/ai/test_gateway.py` — bounded attempts, no infinite retry (FR-004).
- [X] T012 Migration test in `apps/api/tests/test_migrations.py` (extends 002-010's pattern) asserting both tables exist with correct constraints, downgrade cleanly reverses (depends on T004).
- [X] T013 [P] Repository test confirming no update method exists for `AiUsageRecord` fields in `apps/api/tests/ai/test_usage_immutability.py` (FR-014, SC-005, CHK005).

**Checkpoint**: Foundation ready — adapters, gateway orchestration, and repository testable in
isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Gateway invokes a configured model and normalizes the response (Priority: P1) 🎯 MVP

**Goal**: Invoke endpoint with catalog-eligibility enforcement, error normalization, streaming
(FR-001–FR-005).

**Independent Test**: Invoke against each provider adapter with a minimal prompt, confirm normalized
response; invoke an ineligible model, confirm rejection.

### Tests for User Story 1 ⚠️

- [X] T014 [P] [US1] Integration test: invoke eligible model → 200, normalized response (FR-001, FR-002) — `apps/api/tests/ai/test_invoke.py`.
- [X] T015 [P] [US1] Integration test (negative path): invoke ineligible model → 403 `model_not_eligible`, no provider call made (FR-003, SC-002) — `apps/api/tests/ai/test_invoke.py`.
- [X] T016 [P] [US1] Integration test: simulated timeout/error → normalized 502 after bounded retries (FR-004, FR-005) — `apps/api/tests/ai/test_invoke.py`.
- [X] T017 [P] [US1] Integration test: streaming invocation returns normalized chunks regardless of provider (FR-001 scenario 4) — `apps/api/tests/ai/test_invoke_streaming.py`.

### Implementation for User Story 1

- [X] T018 [US1] Implement `apps/api/src/agenith/ai/application/invoke_gateway.py` wrapping `gateway.py` (T008), wired to the calling Project/user context (depends on T008).
- [X] T019 [US1] Implement API route (POST invoke, streaming variant) in `apps/api/src/agenith/ai/api/routes.py`, wired to `get_current_session` + Project membership check (depends on T018).

**Checkpoint**: Invocation independently functional and testable.

---

## Phase 4: User Story 2 - Every completed invocation records usage (Priority: P1)

**Goal**: Usage capture with precise timing, tenant-isolated query (FR-006–FR-007, FR-013–FR-014).

**Independent Test**: Invoke gateway, confirm exactly one usage record with correct fields;
rejected/failed paths behave per FR-006/FR-007.

### Tests for User Story 2 ⚠️

- [X] T020 [P] [US2] Integration test: successful invocation → exactly one usage record, correct provider/model/tokens/latency/context (FR-006, SC-001) — `apps/api/tests/ai/test_usage.py`.
- [X] T021 [P] [US2] Integration test: failed (post-dispatch) invocation → one usage record with `status: failure` (FR-006) — `apps/api/tests/ai/test_usage.py`.
- [X] T022 [P] [US2] Integration test: rejected (pre-dispatch, FR-003) invocation → zero usage records (FR-007) — `apps/api/tests/ai/test_usage.py`.
- [X] T023 [P] [US2] Integration test: streaming invocation produces exactly one usage record at stream completion, not per-chunk (FR-006, CHK003) — `apps/api/tests/ai/test_invoke_streaming.py`.
- [X] T024 [P] [US2] Integration test (negative path — tenant isolation): non-member queries usage → 404 (FR-013) — `apps/api/tests/ai/test_tenant_isolation.py`.

### Implementation for User Story 2

- [X] T025 [US2] Implement `apps/api/src/agenith/ai/application/record_usage.py` wrapping T009's `create_usage_record`, invoked from `gateway.py` (T008) at the precise points FR-006/FR-007 specify (depends on T008, T009).
- [X] T026 [US2] Implement API route (GET usage list) in `apps/api/src/agenith/ai/api/routes.py` (depends on T025, T019).

**Checkpoint**: Usage capture independently functional and testable, layered on Phase 3's
invocation path.

---

## Phase 5: User Story 3 - Estimated cost is calculated and clearly labeled (Priority: P2)

**Goal**: Cost calculation from pricing metadata, unavailable-vs-zero distinction, immutability
under pricing change, estimate labeling (FR-008–FR-011).

**Independent Test**: Configure pricing, invoke gateway, confirm cost estimate matches; change
pricing, confirm existing record unchanged.

### Tests for User Story 3 ⚠️

- [X] T027 [P] [US3] Integration test: priced model → usage record has numeric `estimated_cost` (FR-008) — `apps/api/tests/ai/test_cost_calculation.py`.
- [X] T028 [P] [US3] Integration test: unpriced model → `estimated_cost: null`, `estimated_cost_available: false`, never `0` (FR-009, CHK006) — `apps/api/tests/ai/test_cost_calculation.py`.
- [X] T029 [P] [US3] Integration test: pricing change after usage record creation does not alter existing record's estimate (FR-011) — `apps/api/tests/ai/test_cost_calculation.py`.
- [X] T030 [P] [US3] Contract test: every API response surface displaying cost includes an explicit estimate label/flag (FR-010, SC-004, CHK007) — `apps/api/tests/ai/test_cost_labeling.py`.

### Implementation for User Story 3

- [X] T031 [US3] Implement `apps/api/src/agenith/ai/application/calculate_cost.py` — reads pricing at usage-record-creation time only, never recalculates later (FR-011) (depends on T009).
- [X] T032 [US3] Wire `calculate_cost.py` into `record_usage.py` (T025)'s creation path (depends on T031, T025).
- [X] T033 [US3] Implement `apps/api/src/agenith/ai/application/manage_pricing_metadata.py` — CRUD, Organization-OWNER-only (010's precedent) (depends on T009).
- [X] T034 [US3] Implement API routes (POST/GET pricing) in `apps/api/src/agenith/ai/api/routes.py` (depends on T033, T026).
- [X] T035 [P] [US3] Implement `apps/web/src/features/ai-admin/PricingMetadataForm.tsx`.

**Checkpoint**: Cost estimation independently functional and testable.

---

## Phase 6: User Story 4 - Basic usage/cost dashboard (Priority: P3)

**Goal**: Scoped aggregate dashboard (FR-012–FR-013).

**Independent Test**: Generate usage records across scopes, confirm dashboard shows correct
scoped aggregates.

### Tests for User Story 4 ⚠️

- [X] T036 [P] [US4] Integration test: dashboard aggregates match underlying usage records for an authorized scope (FR-012) — `apps/api/tests/ai/test_dashboard.py`.
- [X] T037 [P] [US4] Integration test (negative path — tenant isolation): non-member dashboard query → 404 (FR-013, SC-003) — `apps/api/tests/ai/test_tenant_isolation.py`.
- [X] T038 [P] [US4] Integration test: Workspace/Organization-scope dashboard rolls up correctly from Project-level data — `apps/api/tests/ai/test_dashboard.py`.

### Implementation for User Story 4

- [X] T039 [US4] Implement `apps/api/src/agenith/ai/application/get_usage_dashboard.py` — scoped aggregation by provider/model/user, `cost_is_estimate: true` always present (depends on T009).
- [X] T040 [US4] Implement API route (GET usage-dashboard) in `apps/api/src/agenith/ai/api/routes.py` (depends on T039, T034).
- [X] T041 [P] [US4] Implement `apps/web/src/features/ai-admin/UsageDashboard.tsx`.

**Checkpoint**: Dashboard independently functional and testable.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T042 [P] Add pt-BR/en-US translation keys for dashboard/pricing UI strings in `apps/web/src/features/ai-admin/i18n/messages.ts` (Constitution XIII).
- [X] T043 Full quickstart.md validation run (all 4 scenarios) against a local environment.
      Re-run as `scripts/validate/check_011_ai_gateway.py`; 11/11 HTTP-reachable checks pass
      (pre-dispatch eligibility rejection with zero usage records, project/org access control,
      pricing CRUD, dashboard shape). By explicit user decision, no real third-party provider
      calls are made from this harness — the only fake-transport injection point
      (`invoke_gateway(..., transport=...)`) is a Python-level seam the backend's own pytest
      suite reaches via `monkeypatch`, not reachable over HTTP. 3 scenarios genuinely requiring a
      live provider round-trip (successful invocation + normalized response, simulated failure →
      502 + failure usage record, cost-estimate population) are `SKIP`ped with the reason
      recorded — a declared gap, not a false pass. Also stripped a stale `/api/` prefix from
      every example in quickstart.md (no route in this codebase has one).
- [X] T044 [P] API documentation review: confirm `contracts/ai-gateway-usage-api.md` matches final route implementations exactly.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, records usage from Phase 3's
  invocation path) → Phase 5 (US3, calculates cost on Phase 4's records) → Phase 6 (US4, dashboards
  Phase 4/5's data) → Phase 7 (Polish).
- US1→US2→US3→US4 form a strict data-dependency chain (each story's tests observe the prior story's
  output), unlike 009's more independent story structure.

## Parallel Execution Examples

- Within Phase 2: T005, T006 (adapter files) in parallel; T010, T011, T013 (test files) in parallel.
- Within Phase 3: T014-T017 (test files) in parallel.
- Within Phase 4: T020-T024 (test files) in parallel.
- Within Phase 5: T027-T030 (test files) in parallel.

## Suggested MVP Scope

User Story 1 (Phase 3) alone: invocation gateway with catalog enforcement and normalization. Story
2 (usage capture) should follow immediately given Constitution XII's auditability requirement makes
an un-audited gateway an incomplete deliverable in practice, even though it is technically a
separate story.
