# Implementation Plan: Organization, Workspace & Project

**Branch**: `003-organization-workspace-project` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/003-organization-workspace-project/spec.md`

## Summary

Deliver the Organization → Workspace → Project tenancy hierarchy: Organization bootstrap
(creator becomes owner, default Workspace auto-created), Workspace CRUD with archive-blocks-on-
active-projects, Project CRUD with PRIVATE/WORKSPACE visibility (WORKSPACE = listing-only
discoverability per clarify), a project switcher, and a home aggregation view — all authorized
server-side via bootstrap `OrganizationMembership`/`ProjectMembership` records layered on top of
002's existing session authentication. No RBAC roles beyond single-owner bootstrap (004's scope).

## Technical Context

**Language/Version**: Python 3.13 (backend); TypeScript 5.8 / Node 22 (web) — unchanged from
`001`/`002`.

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, redis-py (all reused as-is from
`001`/`002`). No new backend dependency — this feature is pure CRUD + authorization over existing
infrastructure, no cryptography/hashing/rate-limiting concerns like `002` had. No new web
dependency — the project switcher/home view use the same `fetch`-based client pattern as `002`'s
`authClient.ts`, no routing library added (still no router in the repo; same constraint as `002`).

**Storage**: PostgreSQL (new tables: `organizations`, `workspaces`, `projects`,
`organization_memberships`, `project_memberships` — data-model.md). No Redis usage in this
feature (no rate-limiting, no ephemeral counters needed for CRUD + authorization checks).

**Testing**: pytest + `TestClient` (backend, from `001`/`002`) covering unit (authorization
predicate logic) and integration (full HTTP flows against a test database) levels, following
`002`'s established pattern (real Postgres via `AGENITH_TEST_DATABASE_URL`, `conftest.py`
fixtures). No new web test runner (same deferral as `001`/`002` — `005+` owns that tooling
decision).

**Target Platform**: Linux server (self-hosted, Docker Compose) — unchanged.

**Project Type**: Web application (API + Web), modular monolith — unchanged. This feature adds
four new backend modules (`organizations`, `workspaces`, `projects`, `memberships`) per
`ARCHITECTURE.md`'s Backend module boundaries list, plus a `tenancy` feature area in
`apps/web/src/`.

**Performance Goals**: Not a throughput-sensitive feature (no concurrent-user target specified);
standard CRUD + authorization-check latency is the relevant bar, no special tuning required.

**Constraints**: Every tenant-scoped endpoint MUST reuse `identity`'s `get_current_session`
dependency (002) as its authentication base, then layer tenant/project authorization on top
(Constitution IV) — no endpoint re-implements session validation. Authorization checks MUST be
server-side and MUST NOT rely on client-supplied Organization/Workspace/Project identifiers alone
without verifying membership (FR-011, FR-016).

**Scale/Scope**: Single self-hosted deployment; no specific org/workspace/project-count target in
this feature.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Applies here? | Compliance |
|---|---|---|
| I. Spec-Driven Development | Yes | spec.md → clarify (1 decision) → this plan, in order. Pass. |
| II. Humans own project decisions | Yes | No AI/agent runtime in this feature; N/A beyond "don't build one." Pass. |
| III. Human-in-the-loop | No | No approval-requiring action in this feature (org/workspace/project CRUD is user-initiated, not agent-initiated). N/A. |
| IV. Tenant/project isolation | Yes | This feature's core purpose — Organization/Workspace/Project authorization enforced server-side via bootstrap membership tables (FR-011, FR-012, FR-016); no client-side-only filtering (FR-014). Pass. |
| V. API-first architecture | Yes | Web project switcher/home view consume the same `/organizations`, `/workspaces`, `/projects` HTTP contracts a future Mobile client (018+) would use; no business rule lives only in the Web client. Pass. |
| VI. Modular monolith before microservices | Yes | Four new modules (`organizations`, `workspaces`, `projects`, `memberships`) inside the existing monolith, no service extraction. Pass. |
| VII. Domain rules vendor-free | Yes | No external provider/vendor involved in this feature (pure internal CRUD + authorization) — N/A beyond "nothing to violate." Pass. |
| VIII. Administrator-governed AI | No | No AI Gateway/model catalog touched. N/A. |
| IX. Agents/skills controlled | No | No agent/skill runtime in this feature. N/A. |
| X. Migration-first data changes | Yes | New Alembic migration adding 5 tables (data-model.md), following `002`'s established pattern; PostgreSQL is system of record; no Redis usage in this feature. Pass. |
| XI. Security by default | Yes | Every tenant-scoped endpoint requires a valid session (reusing `002`'s `get_current_session`) plus explicit membership verification; non-enumeration discipline extended from `002` to Organization/Workspace/Project existence (FR-016). Pass. |
| XII. Auditability | Yes | FR-017 requires creator + timestamps recorded on every Organization/Workspace/Project; reuses `002`'s `AuthAuditEvent`-adjacent pattern is not required here (no security-sensitive auth event, just standard created_by/timestamps) — see research.md for the audit-scope decision. Pass. |
| XIII. i18n from first UI | Yes | All new Web UI (org/workspace/project creation forms, switcher, home empty state) requires `en-US`/`pt-BR` from first commit, extending `002`'s i18n pattern. Pass. |
| XIV. Accessible light/dark UI | Yes | New Web UI surface reuses `001`'s `useTheme` hook rather than introducing a second theming mechanism. Pass. |
| XV. Docker-first self-hosting | No | No new deployable/service/Compose change — code inside existing `api`/`web` containers. N/A. |
| XVI. Quality gates | Yes | Backend unit + integration tests planned (Testing Strategy below) including required negative paths: cross-tenant read/write denial, archived-workspace-with-active-projects block, non-member project access denial. Pass. |
| XVII. Backward-compatible contracts | Yes | New endpoints, not breaking anything existing. Pass. |
| XVIII. GitHub source-of-truth | No | Not touched by this feature. N/A. |
| XIX. S3-compatible storage contract | No | No file/object storage use case in this feature. N/A. |
| XX. Docs evolve with the system | Yes | This plan + spec are the doc update; `ARCHITECTURE.md`'s `organizations`/`workspaces`/`projects`/`memberships` module boundaries are realized here, no contradiction to reconcile. Pass. |

**Result**: No violations. No entries required in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/003-organization-workspace-project/
├── plan.md              # this file
├── research.md           # Phase 0 output
├── data-model.md         # Phase 1 output
├── quickstart.md         # Phase 1 output
├── contracts/
│   └── tenancy-api.md    # Phase 1 output
└── tasks.md              # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

Extends the `001`/`002` monorepo layout; no new top-level directory.

```text
apps/
├── api/
│   ├── src/agenith/
│   │   ├── organizations/               # NEW module
│   │   │   ├── api/
│   │   │   │   └── router.py            # /organizations/* FastAPI routes
│   │   │   ├── application/
│   │   │   │   ├── create_organization.py
│   │   │   │   └── list_organizations.py
│   │   │   ├── domain/
│   │   │   │   ├── entities.py
│   │   │   │   └── errors.py
│   │   │   └── infrastructure/
│   │   │       ├── models.py            # SQLAlchemy ORM: OrganizationModel, OrganizationMembershipModel
│   │   │       └── repository.py
│   │   ├── workspaces/                  # NEW module
│   │   │   ├── api/router.py            # /workspaces/* routes
│   │   │   ├── application/
│   │   │   │   ├── create_workspace.py
│   │   │   │   ├── rename_workspace.py
│   │   │   │   └── archive_workspace.py
│   │   │   ├── domain/{entities,errors}.py
│   │   │   └── infrastructure/{models,repository}.py
│   │   ├── projects/                    # NEW module
│   │   │   ├── api/router.py            # /projects/* routes
│   │   │   ├── application/
│   │   │   │   ├── create_project.py
│   │   │   │   ├── update_project.py
│   │   │   │   ├── archive_project.py
│   │   │   │   └── list_accessible_projects.py  # project switcher + home aggregation
│   │   │   ├── domain/{entities,errors}.py
│   │   │   └── infrastructure/{models,repository}.py
│   │   ├── memberships/                 # NEW module — shared authorization primitives
│   │   │   ├── domain/
│   │   │   │   └── authorization.py     # tenant-aware authorization checks reused across the 3 modules above
│   │   │   └── infrastructure/
│   │   │       └── repository.py        # OrganizationMembership/ProjectMembership queries
│   │   └── main.py                      # existing, wires the 3 new routers
│   ├── migrations/versions/
│   │   └── <rev>_tenancy_tables.py      # NEW — second real migration
│   └── tests/
│       ├── organizations/test_create_organization.py
│       ├── workspaces/{test_create_workspace,test_archive_workspace}.py
│       ├── projects/{test_create_project,test_visibility,test_switcher_and_home}.py
│       └── memberships/test_authorization.py
└── web/
    └── src/
        ├── tenancy/                      # NEW
        │   ├── api/
        │   │   └── tenancyClient.ts      # fetch wrappers for /organizations, /workspaces, /projects
        │   ├── pages/
        │   │   ├── CreateOrganizationPage.tsx
        │   │   ├── WorkspaceSettingsPage.tsx
        │   │   ├── ProjectSettingsPage.tsx
        │   │   └── HomePage.tsx          # aggregation + empty state
        │   ├── components/
        │   │   └── ProjectSwitcher.tsx
        │   └── i18n/
        │       └── messages.ts           # extends 001/002's i18n pattern, tenancy-scoped keys
        └── main.tsx                       # existing, gains routing/wiring to tenancy pages
```

**Structure Decision**: Same Web application shape as `001`/`002`. This feature adds 4 backend
modules (`organizations`, `workspaces`, `projects`, `memberships`) matching `ARCHITECTURE.md`'s
module boundary list exactly (not a single combined `tenancy` module — the architecture already
names these as 4 distinct boundaries), following the established `api/application/domain/
infrastructure` layering. `memberships` holds shared authorization primitives consumed by the
other 3 modules rather than duplicating membership-check logic three times. `apps/mobile` is
untouched — mobile tenancy navigation is `018+`.

## Testing Strategy

- **Backend unit**: authorization predicate logic in `memberships/domain/authorization.py` (e.g.,
  "is user X an active member of Organization Y", "can user X read Project Z given its
  visibility") tested in isolation against fake/stub repositories, mirroring `002`'s
  `password_policy.py`/`rate_limiter.py` contract-test pattern.
- **Backend integration** (pytest + `TestClient` + real test DB, following `002`'s established
  pattern): full HTTP flows per quickstart.md's scenarios, including the required negative paths:
  1. User with no Organization membership attempts to read/write an Organization they don't
     belong to → 403/404, not 200 (FR-011, FR-016).
  2. User attempts to read a PRIVATE Project they are not an explicit member of → 403/404 (FR-012).
  3. User (Workspace member, not Project member) reads a WORKSPACE-visibility Project's listing
     entry (allowed) vs. its content (denied) → confirms listing-only discoverability from
     clarify.
  4. Workspace owner attempts to archive a Workspace that still has an active Project →
     blocked/confirmation-required per FR-006, not a silent cascade.
  5. Project switcher / home aggregation for a user with 0 projects → guided empty state, not an
     error (FR-015).
- **Manual/e2e**: `quickstart.md`'s scenarios, run against a live `001`/`002`-provisioned stack
  before this feature is considered done — same discipline as prior features.

## Complexity Tracking

No Constitution Check violations. Table intentionally omitted.
