# Tasks: AI Provider & Model Catalog

**Input**: Design documents from `/specs/010-ai-provider-model-catalog/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/ai-provider-catalog-api.md](contracts/ai-provider-catalog-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 8 scenarios (credential non-exposure,
encryption round-trip, fail-closed model enablement, role restriction, override narrow-only
invariant, audit completeness, format validation, tenant isolation). Not optional.

**Organization**: Tasks grouped by user story (US1–US3, per spec.md priorities P1/P1/P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3, or blank for Setup/Foundational/Polish

## Path Conventions

One new backend module: `apps/api/src/agenith/ai/{api,application,domain,infrastructure}/`. Tests
in `apps/api/tests/ai/`. One new minimal frontend feature directory:
`apps/web/src/features/ai-admin/`. Authorization extends 004's capability matrix with a stricter
Organization-OWNER-only tier.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New module skeleton, new dependency.

- [X] T001 Add `cryptography>=42.0,<43.0` to `apps/api/pyproject.toml` dependencies (research.md Decision 4).
- [X] T002 [P] Create module skeleton `apps/api/src/agenith/ai/{api,application,domain,infrastructure}/__init__.py`.
- [X] T003 [P] Create test directory `apps/api/tests/ai/__init__.py`.
- [X] T004 [P] Create frontend feature directory `apps/web/src/features/ai-admin/` with `i18n/messages.ts` scaffold (pt-BR/en-US keys empty, per 005's catalog pattern).

**Checkpoint**: Module trees and dependency exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, encryption wrapper, provider registry, and extended capability matrix every
user story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–5.

- [X] T005 Define SQLAlchemy ORM models for `AiProviderCredential`, `AiModelCatalogEntry`, `AiWorkspaceModelOverride`, `WorkspaceOverridePermission` in `apps/api/src/agenith/ai/infrastructure/models.py` per data-model.md, including the `(organization_id, provider)` and `(organization_id, provider_credential_id, model_id)` unique constraints.
- [X] T006 Generate the Alembic migration `apps/api/migrations/versions/<rev>_ai_provider_catalog_tables.py` creating all 4 tables from T005 (depends on T005).
- [X] T007 [P] Implement `apps/api/src/agenith/ai/infrastructure/encryption.py` — Fernet encrypt/decrypt wrapper, key sourced from app config (research.md Decision 1), plus a `mask(value) -> str` helper (last-4-chars display, FR-003).
- [X] T008 [P] Implement `apps/api/src/agenith/ai/domain/provider_registry.py` — adapter interface + OpenAI/Anthropic/Google/NVIDIA identifiers and format-validation regexes (FR-001, FR-015, research.md Decision 2), no live API calls.
- [X] T009 [P] Implement `apps/api/src/agenith/ai/domain/entities.py` (dataclasses for all 4 entities) and `apps/api/src/agenith/ai/domain/errors.py` (`NoCredentialForProvider`, `OverrideNotPermitted`, `InvalidKeyFormat`), framework-free (Constitution VII).
- [X] T010 Extend `apps/api/src/agenith/memberships/domain/capability_matrix.py` (004, following 006/007/008/009's precedent) with an Organization-OWNER-only `ai:credential:manage` capability and standard-membership `ai:catalog:view`/`ai:override:manage` capabilities — additive only.
- [X] T011 Implement `apps/api/src/agenith/ai/infrastructure/repository.py` — CRUD for all 4 entities, `get_effective_catalog(workspace_id)` implementing data-model.md's computed read-model (depends on T005).

### Foundational tests

- [X] T012 [P] Unit tests for `encryption.py` in `apps/api/tests/ai/test_encryption.py` — encrypt→store→decrypt round-trip returns original plaintext; masked display never contains full value.
- [X] T013 [P] Unit tests for `provider_registry.py` format validation in `apps/api/tests/ai/test_provider_registry.py` — valid formats accepted, malformed rejected per provider (FR-015).
- [X] T014 [P] Unit tests for capability matrix extension in `apps/api/tests/ai/test_capabilities.py` — non-OWNER denied `ai:credential:manage` regardless of any other role/capability held.
- [X] T015 Migration test in `apps/api/tests/test_migrations.py` (extends 002-009's pattern) asserting all 4 tables exist with correct constraints, downgrade cleanly reverses (depends on T006).

**Checkpoint**: Foundation ready — encryption, provider registry, capability extension, and
repository testable in isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - Organization owner configures a provider's credentials (Priority: P1) 🎯 MVP

**Goal**: Credential configure/rotate/list with strict non-exposure (FR-002–FR-005, FR-014, FR-015,
FR-016).

**Independent Test**: OWNER submits an API key, confirms masked-only responses, confirms non-OWNER
denial.

### Tests for User Story 1 ⚠️

- [X] T016 [P] [US1] Integration test: OWNER configures a provider credential → 201, masked response only, raw value absent from body/logs (FR-003, SC-001) — `apps/api/tests/ai/test_configure_credential.py`.
- [X] T017 [P] [US1] Integration test: rotate credential → 200, old key unusable, new masked display shown (FR-004) — `apps/api/tests/ai/test_rotate_credential.py`.
- [X] T018 [P] [US1] Integration test (negative path): non-OWNER attempts configure/view → 403 (FR-005, SC-003) — `apps/api/tests/ai/test_role_restriction.py`.
- [X] T019 [P] [US1] Integration test (negative path): malformed API key format → 400, no record persisted (FR-015) — `apps/api/tests/ai/test_configure_credential.py`.
- [X] T020 [P] [US1] Integration test (negative path — tenant isolation): non-member GET providers → 404 (FR-016) — `apps/api/tests/ai/test_tenant_isolation.py`.
- [X] T021 [P] [US1] Integration test: every credential mutation (configure/rotate/delete) produces an audit entry with no credential value present (FR-014, SC-004) — `apps/api/tests/ai/test_audit_trail.py`.

### Implementation for User Story 1

- [X] T022 [US1] Implement `apps/api/src/agenith/ai/application/configure_provider_credential.py` — validates format (T008), encrypts (T007), writes audit entry (depends on T007, T008, T011).
- [X] T023 [US1] Implement `apps/api/src/agenith/ai/application/rotate_provider_credential.py` — replaces encrypted value, does NOT cascade-disable dependents (FR-010 exemption) (depends on T007, T011).
- [X] T024 [US1] Implement `apps/api/src/agenith/ai/application/remove_provider_credential.py` — cascades disable to dependent catalog entries (FR-010) (depends on T011).
- [X] T025 [US1] Implement API routes (POST/GET/DELETE credential) in `apps/api/src/agenith/ai/api/routes.py`, wired to `get_current_session` + `ai:credential:manage` capability check (depends on T022-T024, T010).
- [X] T026 [P] [US1] Implement `apps/web/src/features/ai-admin/ProviderCredentialForm.tsx` — configure/rotate form, displays masked value only, never echoes submitted plaintext back after save.

**Checkpoint**: Credential management independently functional and testable.

---

## Phase 4: User Story 2 - Organization owner curates the enabled model catalog (Priority: P1)

**Goal**: Model register/enable/disable with fail-closed default (FR-006–FR-010).

**Independent Test**: OWNER registers a model (disabled by default), enables it, confirms
selectable; disables it, confirms not selectable.

### Tests for User Story 2 ⚠️

- [X] T027 [P] [US2] Integration test: register model → 201, `enabled: false` by default (FR-007) — `apps/api/tests/ai/test_register_model.py`.
- [X] T028 [P] [US2] Integration test: enable model → 200, appears in effective catalog (FR-009) — `apps/api/tests/ai/test_enable_model.py`.
- [X] T029 [P] [US2] Integration test (negative path): register/enable against a provider with no credential → 400 `no_credential_for_provider` (FR-008, SC-002) — `apps/api/tests/ai/test_fail_closed.py`.
- [X] T030 [P] [US2] Integration test: removing a credential cascades to disable its catalog entries (FR-010) — `apps/api/tests/ai/test_fail_closed.py`.
- [X] T031 [P] [US2] Integration test: rotating a credential does NOT cascade-disable (FR-010 exemption) — `apps/api/tests/ai/test_fail_closed.py`.

### Implementation for User Story 2

- [X] T032 [US2] Implement `apps/api/src/agenith/ai/application/register_model.py` — validates live credential exists (FR-008) (depends on T011).
- [X] T033 [US2] Implement `apps/api/src/agenith/ai/application/enable_model.py` and `disable_model.py` (depends on T011).
- [X] T034 [US2] Implement `apps/api/src/agenith/ai/application/get_effective_catalog.py` wrapping T011's repository method (depends on T011).
- [X] T035 [US2] Implement API routes (POST/PATCH/GET catalog, GET effective-catalog) in `apps/api/src/agenith/ai/api/routes.py` (depends on T032-T034, T025).
- [X] T036 [P] [US2] Implement `apps/web/src/features/ai-admin/ModelCatalogList.tsx` — register/enable/disable list.

**Checkpoint**: Catalog management independently functional and testable, layered on Phase 3's
credential foundation.

---

## Phase 5: User Story 3 - Workspace owner applies a permitted override (Priority: P3)

**Goal**: Narrow-only Workspace override gated by explicit permission (FR-011–FR-013).

**Independent Test**: Grant override permission, narrow a model in one Workspace, confirm other
Workspaces unaffected.

### Tests for User Story 3 ⚠️

- [X] T037 [P] [US3] Integration test (negative path): override attempt without granted permission → 403 `override_not_permitted` (FR-013) — `apps/api/tests/ai/test_workspace_override.py`.
- [X] T038 [P] [US3] Integration test: grant permission → 200; subsequent override → 201 (FR-011, FR-012) — `apps/api/tests/ai/test_workspace_override.py`.
- [X] T039 [P] [US3] Integration test: override in one Workspace does not affect another Workspace's effective catalog in the same Organization (FR-012, SC-005) — `apps/api/tests/ai/test_workspace_override.py`.
- [X] T040 [P] [US3] Integration test: removing an override restores the model to the Workspace's effective catalog (re-widening the override, not the Organization's catalog) — `apps/api/tests/ai/test_workspace_override.py`.

### Implementation for User Story 3

- [X] T041 [US3] Implement `apps/api/src/agenith/ai/application/grant_workspace_override_permission.py` (depends on T011).
- [X] T042 [US3] Implement `apps/api/src/agenith/ai/application/set_workspace_override.py` and a corresponding remove function — enforces `override_permitted` check (FR-013) (depends on T011).
- [X] T043 [US3] Implement API routes (PATCH override-permission, PUT/DELETE overrides) in `apps/api/src/agenith/ai/api/routes.py` (depends on T041, T042, T035).
- [X] T044 [P] [US3] Implement `apps/web/src/features/ai-admin/WorkspaceOverridePanel.tsx` — grant permission + narrow catalog UI.

**Checkpoint**: Workspace overrides independently functional and testable.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T045 [P] Add pt-BR/en-US translation keys for all ai-admin UI strings in `apps/web/src/features/ai-admin/i18n/messages.ts` (Constitution XIII).
- [X] T046 [P] Log-scrubbing review: confirm no code path logs the raw credential value at any log level, including debug (FR-003 extended to logs, CHK001).
- [X] T047 Full quickstart.md validation run (all 3 scenarios) against a local environment.
      Re-run as `scripts/validate/check_010_ai_catalog.py`; 24/24 checks pass (masked credential
      round-trip incl. rotation, fail-closed catalog default, auto-disable on credential removal,
      workspace narrow-only overrides). Two doc-only fixes, code was already correct: (1)
      quickstart.md's curl examples were all prefixed `/api/...`, which doesn't exist on any
      router in this codebase; (2) every `/workspaces/{id}/ai/...` endpoint requires an explicit
      `WorkspaceMembership` (its own contract says so: "404 No Workspace membership"), which
      isn't granted automatically by creating the Organization/Workspace — the quickstart never
      mentioned this prerequisite, so following it literally 404s at Scenario 2 step 2. Added the
      missing prerequisite step (004's `PATCH /workspaces/{id}/members/{user_id}`) and stripped
      the `/api` prefix throughout.
- [X] T048 [P] API documentation review: confirm `contracts/ai-provider-catalog-api.md` matches final route implementations exactly.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, builds on Phase 3's credential
  existence check) → Phase 5 (US3, builds on Phase 4's catalog entries) → Phase 6 (Polish).
- US1 and US2 are both P1 but sequenced because US2's fail-closed tests (T029-T031) require US1's
  credential endpoints to exist first — a practical implementation-order dependency, not a
  requirements-level one.
- US3 (P3) depends on US2's catalog entries existing to have something to override.

## Parallel Execution Examples

- Within Phase 2: T007, T008, T009 in parallel (different files) after T005/T006 land.
- Within Phase 3: T016-T021 (all test files) in parallel.
- Within Phase 4: T027-T031 (all test files) in parallel.
- Within Phase 5: T037-T040 (all test files) in parallel.

## Suggested MVP Scope

User Story 1 (Phase 3) alone: credential configure/rotate/list with strict non-exposure. Delivers
the security-critical foundation; catalog curation (Phase 4) and Workspace overrides (Phase 5) layer
on top.
