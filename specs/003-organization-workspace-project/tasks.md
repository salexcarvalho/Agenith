# Tasks: Organization, Workspace & Project

**Input**: Design documents from `/specs/003-organization-workspace-project/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/tenancy-api.md](contracts/tenancy-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 5 negative-path scenarios (cross-org access denial, PRIVATE-project-non-member denial, WORKSPACE-visibility listing-vs-content distinction, archive-block-on-active-projects, zero-projects empty state) plus positive-path coverage per user story. Not optional for this feature.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P2/P1/P2) for independent implementation/testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

Extends the `001`/`002` monorepo (see plan.md Project Structure): 4 new modules, each layered
`api/application/domain/infrastructure` —
`apps/api/src/agenith/{organizations,workspaces,projects,memberships}/{api,application,domain,infrastructure}/`,
tests under `apps/api/tests/{organizations,workspaces,projects,memberships}/`,
migrations under `apps/api/migrations/versions/`. No new web/mobile UI in this feature's scope
(API-first; UI consumption is a later feature's concern).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Scaffold the 4 new module directories. No new backend dependency (research.md: zero
new deps needed).

- [X] T001 [P] Create empty module skeletons: `apps/api/src/agenith/organizations/{api,application,domain,infrastructure}/__init__.py`.
- [X] T002 [P] Create empty module skeletons: `apps/api/src/agenith/workspaces/{api,application,domain,infrastructure}/__init__.py`.
- [X] T003 [P] Create empty module skeletons: `apps/api/src/agenith/projects/{api,application,domain,infrastructure}/__init__.py`.
- [X] T004 [P] Create empty module skeletons: `apps/api/src/agenith/memberships/{api,application,domain,infrastructure}/__init__.py`.
- [X] T005 [P] Create test directories `apps/api/tests/{organizations,workspaces,projects,memberships}/__init__.py`.

**Checkpoint**: Module tree exists for all 4 modules.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Domain tables, ORM models, and the migration every user story's persistence depends
on, plus the shared tenant-authorization dependency chain (Constitution IV). No user story can be
implemented until this phase is done.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [X] T006 Define SQLAlchemy ORM models for `Organization`, `Workspace`, `Project`, `OrganizationMembership`, `ProjectMembership` in their respective modules' `infrastructure/models.py` per data-model.md field tables (UUID PKs, FKs, `archived_at` nullable timestamptz on Workspace/Project, `role` enum with single `OWNER` value on OrganizationMembership, unique constraints on `(organization_id, user_id)` and `(project_id, user_id)`).
- [X] T007 Generate the Alembic migration `apps/api/migrations/versions/<rev>_tenancy_tables.py` creating the 5 tables + required indexes/uniques from T006's models (depends on T006).
- [X] T008 [P] Implement `apps/api/src/agenith/organizations/domain/entities.py` and `apps/api/src/agenith/organizations/domain/errors.py` — framework-free Organization dataclass + domain errors (e.g. `OrganizationNameInvalid`), no SQLAlchemy import (Constitution VII).
- [X] T009 [P] Implement `apps/api/src/agenith/workspaces/domain/entities.py` and `apps/api/src/agenith/workspaces/domain/errors.py` — Workspace dataclass + errors (e.g. `WorkspaceHasActiveProjects`, `WorkspaceNotFound`).
- [X] T010 [P] Implement `apps/api/src/agenith/projects/domain/entities.py` and `apps/api/src/agenith/projects/domain/errors.py` — Project dataclass (with `PRIVATE`/`WORKSPACE` visibility enum) + errors (e.g. `ProjectNotFound`, `InvalidVisibility`).
- [X] T011 [P] Implement `apps/api/src/agenith/memberships/domain/entities.py` — `OrganizationMembership`/`ProjectMembership` dataclasses.
- [X] T012 Implement `apps/api/src/agenith/organizations/infrastructure/repository.py` — CRUD + `list_for_user(user_id)` against T006's models (depends on T006).
- [X] T013 Implement `apps/api/src/agenith/workspaces/infrastructure/repository.py` — CRUD + `count_active_projects(workspace_id)` (used by FR-006 archive-block) (depends on T006).
- [X] T014 Implement `apps/api/src/agenith/projects/infrastructure/repository.py` — CRUD + `list_visible_in_workspace(workspace_id, user_id)` (WORKSPACE-visibility listing-only query per FR-012) + `list_for_member(user_id)` (switcher/home query per FR-013) (depends on T006).
- [X] T015 Implement `apps/api/src/agenith/memberships/infrastructure/repository.py` — `OrganizationMembership`/`ProjectMembership` CRUD, including `has_organization_membership(user_id, organization_id)` and `has_project_membership(user_id, project_id)` lookups (depends on T006).
- [X] T016 Implement `apps/api/src/agenith/memberships/api/dependencies.py` — FastAPI authorization dependencies layered on `identity.api.dependencies.get_current_session` (reused, not recreated): `require_organization_member(organization_id)`, `require_project_member(project_id)`, `require_workspace_parent_org_member(workspace_id)` — each raises 404 (never 403) when the relationship is absent, per FR-016/research.md non-enumeration decision (depends on T015).
- [X] T017 Wire the 4 new modules' router placeholders into `apps/api/src/agenith/main.py` (empty `APIRouter`s for organizations/workspaces/projects, populated incrementally by each user story below).

### Foundational tests

- [X] T018 [P] Unit tests for domain entities/errors (Organization/Workspace/Project dataclasses, visibility enum validation) in `apps/api/tests/organizations/test_entities.py`, `apps/api/tests/workspaces/test_entities.py`, `apps/api/tests/projects/test_entities.py`.
- [X] T019 [P] Unit tests for `memberships/api/dependencies.py` against fake repositories, asserting every denial path returns a 404-shaped outcome (never 403) in `apps/api/tests/memberships/test_dependencies.py`.
- [X] T020 Migration test in `apps/api/tests/test_migrations.py` (extends `002`'s pattern) asserting the 5 tenancy tables and their uniques/indexes exist after upgrade, and that downgrade cleanly reverses (depends on T007).

**Checkpoint**: Foundation ready — tables migrated, domain/infrastructure primitives and the
shared tenant-authorization dependency chain testable in isolation, user story implementation can
begin.

---

## Phase 3: User Story 1 - Bootstrap an organization and first workspace (Priority: P1) 🎯 MVP

**Goal**: Organization creation with automatic OWNER membership + default Workspace provisioning,
transactionally (FR-001, FR-002, FR-017).

**Independent Test**: A verified user submits an organization name → an Organization is created
with that user as owner → exactly one Workspace exists under it afterward.

### Tests for User Story 1 ⚠️

- [X] T021 [P] [US1] Integration test: create Organization → 201, `OrganizationMembership` row with role OWNER created, exactly one default Workspace created, all in one transaction — `apps/api/tests/organizations/test_create_organization.py`.
- [X] T022 [P] [US1] Integration test: user who already owns one Organization creates a second → independent Organization created, first one's membership/data untouched — `apps/api/tests/organizations/test_create_organization.py`.
- [X] T023 [P] [US1] Integration test: empty or over-max-length Organization name → 422 naming the violated rule — `apps/api/tests/organizations/test_create_organization.py`.
- [X] T024 [P] [US1] Integration test: `GET /organizations` lists only Organizations the caller has a membership row in — `apps/api/tests/organizations/test_list_organizations.py`.

### Implementation for User Story 1

- [X] T025 [US1] Implement `apps/api/src/agenith/organizations/application/create_organization.py` — validates name (non-empty, max length), creates Organization (T012), creates `OrganizationMembership` with role OWNER (T015), creates default Workspace via `workspaces` repository (T013), all in one DB transaction; records `created_by`/timestamps (FR-017) (depends on T012, T013, T015).
- [X] T026 [US1] Implement `apps/api/src/agenith/organizations/application/list_organizations.py` — lists Organizations for the caller via membership lookup (depends on T012, T015).
- [X] T027 [US1] Add `POST /organizations` and `GET /organizations` routes to `apps/api/src/agenith/organizations/api/router.py` per contracts/tenancy-api.md, wired to T025/T026, protected by `get_current_session` (depends on T025, T026, T017).

**Checkpoint**: User Story 1 independently functional — organization bootstrap + default workspace
provisioning complete and tested.

---

## Phase 4: User Story 3 - Manage projects within a workspace (Priority: P1) 🎯 MVP

**Goal**: Project CRUD with PRIVATE/WORKSPACE visibility, creator auto-membership, tenant-isolated
access (FR-007–FR-012).

**Independent Test**: Create a Project within a Workspace with an explicit visibility setting →
retrievable by an authorized member, not retrievable by an unauthorized one.

### Tests for User Story 3 ⚠️

- [X] T028 [P] [US3] Integration test: create Project with PRIVATE visibility → 201, `ProjectMembership` row created for creator in same transaction, visible only to explicit members — `apps/api/tests/projects/test_create_project.py`.
- [X] T029 [P] [US3] Integration test: create Project with WORKSPACE visibility → appears in `GET /workspaces/{id}/projects` for other Workspace members with `is_member: false`, but `GET /projects/{id}` on it by a non-member → 404 (listing-only, FR-012) — `apps/api/tests/projects/test_visibility.py`.
- [X] T030 [P] [US3] Integration test: rename/change visibility of an existing Project by an authorized member → 200, change persisted and immediately reflected in listings/access checks — `apps/api/tests/projects/test_update_project.py`.
- [X] T031 [P] [US3] Integration test: archive a Project → excluded from default active-project views, data retained — `apps/api/tests/projects/test_archive_project.py`.
- [X] T032 [P] [US3] Integration test (negative path — PRIVATE-project-non-member denial): a user with Organization/Workspace membership but no `ProjectMembership` gets 404 reading a PRIVATE Project's content, confirming Org/Workspace membership alone is insufficient (FR-011c) — `apps/api/tests/projects/test_tenant_isolation.py`.
- [X] T033 [P] [US3] Integration test (negative path — cross-org access denial): a user with zero relationship to an Organization gets 404 (not 403) on every Project/Workspace/Organization read and write under it — `apps/api/tests/projects/test_tenant_isolation.py`.
- [X] T034 [P] [US3] Integration test: create Project under a Workspace the caller has no `OrganizationMembership` for → 404, no Project created — `apps/api/tests/projects/test_create_project.py`.
- [X] T035 [P] [US3] Integration test: invalid `visibility` value on create/update → 422 — `apps/api/tests/projects/test_create_project.py`.

### Implementation for User Story 3

- [X] T036 [US3] Implement `apps/api/src/agenith/projects/application/create_project.py` — validates parent Workspace's Organization membership via `memberships` dependency, creates Project (T014) + `ProjectMembership` for creator (T015) in one transaction; records `created_by`/timestamps (depends on T014, T015, T016).
- [X] T037 [US3] Implement `apps/api/src/agenith/projects/application/update_project.py` — rename and/or visibility change, requires `ProjectMembership` (depends on T014, T016).
- [X] T038 [US3] Implement `apps/api/src/agenith/projects/application/archive_project.py` — sets `archived_at`, requires `ProjectMembership` (depends on T014, T016).
- [X] T039 [US3] Implement `apps/api/src/agenith/projects/application/list_workspace_projects.py` — PRIVATE Projects the caller is a member of + all WORKSPACE Projects with `is_member` flag, requires `OrganizationMembership` for the Workspace's parent Organization (depends on T014, T016).
- [X] T040 [US3] Add `POST /projects`, `PATCH /projects/{id}`, `POST /projects/{id}/archive`, `GET /workspaces/{id}/projects` routes to `apps/api/src/agenith/projects/api/router.py` per contracts/tenancy-api.md, wired to T036–T039 (depends on T036, T037, T038, T039, T017).

**Checkpoint**: User Stories 1 AND 3 both independently functional — organization bootstrap
through project creation/visibility/archival complete and tested.

---

## Phase 5: User Story 2 - Manage workspaces within an organization (Priority: P2)

**Goal**: Workspace CRUD with archive-blocked-by-active-projects enforcement (FR-003–FR-006).

**Independent Test**: Create a Workspace under an existing Organization, rename it, archive it —
each action reflected; archived workspaces excluded from default active listings.

### Tests for User Story 2 ⚠️

- [X] T041 [P] [US2] Integration test: create Workspace under an owned Organization → 201, appears in the Organization's workspace list — `apps/api/tests/workspaces/test_create_workspace.py`.
- [X] T042 [P] [US2] Integration test: rename an existing Workspace → 200, new name persisted and reflected everywhere referenced — `apps/api/tests/workspaces/test_update_workspace.py`.
- [X] T043 [P] [US2] Integration test: archive a Workspace with zero Projects → 200, excluded from default active-workspace views, not deleted — `apps/api/tests/workspaces/test_archive_workspace.py`.
- [X] T044 [P] [US2] Integration test (negative path — archive-block-on-active-projects): archive a Workspace with ≥1 non-archived Project → 409 `workspace_has_active_projects` with correct `active_project_count`, nothing archived (FR-006) — `apps/api/tests/workspaces/test_archive_workspace.py`.
- [X] T045 [P] [US2] Integration test: archiving the auto-created default Workspace follows the identical block rule as any other Workspace (no special case, FR-006) — `apps/api/tests/workspaces/test_archive_workspace.py`.
- [X] T046 [P] [US2] Integration test: create Workspace under an Organization the caller has no `OrganizationMembership` for → 404, no Workspace created (FR-016) — `apps/api/tests/workspaces/test_tenant_isolation.py`.

### Implementation for User Story 2

- [X] T047 [US2] Implement `apps/api/src/agenith/workspaces/application/create_workspace.py` — requires `OrganizationMembership` for `organization_id` (depends on T013, T016).
- [X] T048 [US2] Implement `apps/api/src/agenith/workspaces/application/update_workspace.py` — rename only in this feature's scope, requires access (depends on T013, T016).
- [X] T049 [US2] Implement `apps/api/src/agenith/workspaces/application/archive_workspace.py` — checks `count_active_projects` (T013) first, raises `WorkspaceHasActiveProjects` (409) if ≥1, else sets `archived_at`; applies identically to the default Workspace, no special case (FR-006) (depends on T013, T016).
- [X] T050 [US2] Implement `apps/api/src/agenith/workspaces/application/list_workspaces.py` — active by default, `include_archived=true` flag for archived ones, requires `OrganizationMembership` (depends on T013, T016).
- [X] T051 [US2] Add `POST /workspaces`, `PATCH /workspaces/{id}`, `POST /workspaces/{id}/archive`, `GET /workspaces?organization_id={id}` routes to `apps/api/src/agenith/workspaces/api/router.py` per contracts/tenancy-api.md, wired to T047–T050 (depends on T047, T048, T049, T050, T017).

**Checkpoint**: User Stories 1, 2 AND 3 all independently functional — full org→workspace→project
lifecycle complete and tested.

---

## Phase 6: User Story 4 - Navigate and switch between multiple projects (Priority: P2)

**Goal**: Project switcher (membership-scoped) and home aggregation with zero-projects empty state
(FR-013–FR-015).

**Independent Test**: A user belonging to two or more Projects across different Workspaces sees
exactly those Projects in the switcher grouped by Workspace/Organization, and selecting one loads
its context; a user with zero Projects sees a guided empty state.

### Tests for User Story 4 ⚠️

- [X] T052 [P] [US4] Integration test: `GET /projects/switcher` lists exactly the caller's `ProjectMembership` Projects grouped by Workspace/Organization — excludes WORKSPACE-visibility Projects the caller can only see listed but isn't a member of (switcher is membership-scoped, not listing-scoped) — `apps/api/tests/projects/test_switcher.py`.
- [X] T053 [P] [US4] Integration test (negative path — zero-projects empty state): `GET /home` for a user with zero Projects → 200, `has_zero_projects: true`, `projects: []` (not an error or blank view, FR-015) — `apps/api/tests/projects/test_home.py`.
- [X] T054 [P] [US4] Integration test: `GET /home` for a user with N Projects across multiple Workspaces → exactly N Projects returned, zero false positives/negatives (SC-003) — `apps/api/tests/projects/test_home.py`.

### Implementation for User Story 4

- [X] T055 [US4] Implement `apps/api/src/agenith/projects/application/project_switcher.py` — every Project the caller has explicit `ProjectMembership` in, grouped by Workspace/Organization, via `list_for_member` (T014) (depends on T014).
- [X] T056 [US4] Implement `apps/api/src/agenith/projects/application/home_aggregation.py` — aggregates caller's accessible Projects via T055's query, sets `has_zero_projects` boolean; assigned-work fields left `null`/empty (no work-item feature exists yet) (depends on T055).
- [X] T057 [US4] Add `GET /projects/switcher` and `GET /home` routes to `apps/api/src/agenith/projects/api/router.py` per contracts/tenancy-api.md, wired to T055/T056 (depends on T055, T056, T017).

**Checkpoint**: All 4 user stories independently functional — full tenancy hierarchy, project
lifecycle, and navigation complete and tested.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories.

- [X] T058 Run `ruff check` and `mypy` across the 4 new modules, fix findings.
- [X] T059 Run quickstart.md validation end-to-end against `make dev-up` (all 7 scenario groups, including the device-b/device-c non-enumeration and listing-only checks).
      Re-run as `scripts/validate/check_003_tenancy.py`; 30 checks pass against a live stack.
      The run found `GET /projects/{id}` missing entirely — referenced by T029/T032 and by
      quickstart sections 5-6, worked around client-side by mobile (019) — and `GET
      /organizations` omitting the caller's `role` the contract specifies. Both implemented
      with tests. Quickstart paths corrected to the ones the router actually serves
      (`/projects/home`, `/projects/workspaces/{id}/projects`).
- [X] T060 [P] Add CHANGELOG/docs note in `docs/architecture/ARCHITECTURE.md` if module boundaries need clarification (only if T001–T057 revealed a drift from the documented module list).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories (tables + shared
  `memberships` authorization dependency chain every story's routes call).
- **User Stories (Phase 3–6)**: All depend on Foundational completion.
  - US1 (Phase 3) has no dependency on other stories — it's the entry point.
  - US3 (Phase 4) depends on Workspaces existing to create Projects into, but only needs US1's
    default-Workspace provisioning at the data level, not US2's Workspace-management endpoints —
    implementable/testable right after Foundational using the default Workspace T025 creates.
  - US2 (Phase 5) is independently testable on its own once Foundational is done; sequenced after
    US3 here only because both are needed for the archive-block test (T044) to exercise a
    realistic Workspace-with-Projects scenario, but there is no hard code dependency.
  - US4 (Phase 6) depends on US1 and US3 existing (there must be Organizations/Workspaces/Projects
    to switch between and aggregate).
- **Polish (Phase 7)**: Depends on all 4 user stories being complete.

### Within Each User Story

- Tests MUST be written and FAIL before implementation.
- Domain/repository (Foundational) before application services.
- Application services before routes.
- Story complete before moving to next priority.

### Parallel opportunities

- All Setup tasks (T001–T005) run in parallel.
- Foundational domain-entity tasks (T008–T011) run in parallel; repository tasks (T012–T015) run
  in parallel with each other after T006/T007 land, but T016 depends on T015.
- All [P]-marked test tasks within a user story phase run in parallel.
- US1 and US3 can be staffed in parallel once Foundational is done (US3 only needs US1's
  Organization+default-Workspace data shape, not US1's endpoints, to be testable in isolation with
  its own fixtures).

---

## Implementation Strategy

### MVP First (User Stories 1 + 3)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories).
3. Complete Phase 3: User Story 1 (organization bootstrap).
4. Complete Phase 4: User Story 3 (project creation/visibility) — together with US1 this is the
   minimum viable tenancy hierarchy every later feature (004+) attaches to.
5. **STOP and VALIDATE**: quickstart.md scenarios 1 and 4 pass independently.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → test independently (org bootstrap works).
3. US3 → test independently (projects creatable/visible correctly) — MVP reached.
4. US2 → test independently (workspace management, archive-block).
5. US4 → test independently (switcher/home aggregation) — full feature complete.
