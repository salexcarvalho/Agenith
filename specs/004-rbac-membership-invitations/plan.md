# Implementation Plan: RBAC, Membership & Invitations

**Branch**: `004-rbac-membership-invitations` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/004-rbac-membership-invitations/spec.md`

## Summary

Extends 003's bootstrap-only tenancy membership model into full RBAC: Organization roles
(OWNER/ADMIN/MEMBER), a new WorkspaceMembership table with roles (OWNER/ADMIN/MEMBER/VIEWER), and
Project roles (PROJECT_MANAGER/EDITOR/MEMBER/VIEWER) plus an `approver` capability flag. Adds the
member-proposes → Project-Manager-approves → invitee-accepts invitation lifecycle with expiry/
cancel/revoke, and a dedicated authorization audit trail. Reuses 003's `memberships` module as the
extension point — its authorization dependencies gain role/capability awareness rather than being
replaced, and its `organizations`/`workspaces`/`projects` repositories/domain entities are extended
in place, not duplicated.

## Technical Context

**Language/Version**: Python 3.13 (backend, unchanged from 001/002/003), TypeScript 5.8 (web,
unchanged) — no web/mobile UI in this feature's scope (API-first; UI consumption deferred).

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, pydantic-settings, structlog (all reused
from 001/002/003). No new backend dependency — role/capability matrix logic, invitation state
machine, and expiry checks are all pure Python + PostgreSQL, no new library needed.

**Storage**: PostgreSQL (system of record, per Constitution X) — 1 altered table
(OrganizationMembership.role enum extension), 1 new table (WorkspaceMembership), 1 altered table
(ProjectMembership gains role + approver columns), 2 new tables (ProjectInvitation,
AuthorizationAuditEvent). Redis not used (no ephemeral/async concern in this feature — invitation
expiry is checked at read/action time against a `expires_at` timestamp column, not a TTL-driven
background job, consistent with 003's research.md pattern of preferring simple server-side checks
over background infrastructure where correctness doesn't require it).

**Testing**: pytest + FastAPI TestClient against a real PostgreSQL test database, following
002/003's established integration-test pattern (no mocked DB for tenant/authorization paths).

**Target Platform**: Linux server (Docker Compose), unchanged.

**Project Type**: Web application (API-first backend; no new frontend/mobile work this feature).

**Performance Goals**: No new performance target beyond 001/002/003's baseline — this is CRUD +
state-machine logic over indexed foreign keys, not a hot path.

**Constraints**: All role-assignment and invitation-lifecycle authorization decisions MUST be
server-side (FR-018); fail-closed default for any capability check not explicitly defined in the
role matrix (spec Edge Cases).

**Scale/Scope**: 5 new/altered tables, 4 extended/new modules' worth of application logic
(`organizations`, `workspaces`, `projects` gain role-assignment endpoints; `memberships` gains the
full capability matrix and the new `invitations` sub-domain). No new top-level module — invitations
live inside `memberships` since they're fundamentally an authorization-lifecycle concern, matching
`docs/architecture/ARCHITECTURE.md`'s module list (no separate `invitations` module is named there).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed via `/prepare-features` queue |
| II | Humans own project decisions | Pass | Multi-PM and WorkspaceMembership-default-role decisions surfaced to human via clarify, not silently assumed |
| III | Human-in-the-loop is a domain primitive | Pass | This feature's entire purpose is building an explicit approval gate (PM approval) between proposal and access — the strongest expression of this principle in the roadmap so far |
| IV | Tenant and project isolation | Pass | All role-assignment/invitation actions layer on 003's per-level authorization dependencies (`require_organization_member` etc.), extended with capability checks; FR-019 carries forward non-enumeration |
| V | API-first architecture | Pass | Pure backend API feature, no client-only logic |
| VI | Modular monolith before microservices | Pass | No new module boundary; invitations placed inside `memberships` |
| VII | Domain rules do not depend on vendors | Pass | No vendor SDK involved |
| VIII | Administrator-governed AI | N/A | No AI involved in this feature |
| IX | Agents and skills are controlled capabilities | N/A | Not applicable |
| X | Data changes are migration-first | Pass | All 5 table changes via Alembic migration, no ORM-only drift |
| XI | Security by default | Pass | Fail-closed capability default (spec Edge Cases), server-side enforcement (FR-018), least-privilege WorkspaceMembership default (VIEWER, per clarify) |
| XII | Auditability and traceability | Pass | New `AuthorizationAuditEvent` table covers every invitation transition + role change (FR-017); reasoning for a new table (not reusing 002's `auth_audit_events`) documented in research.md |
| XIII | i18n from first UI implementation | N/A | No UI in this feature's scope |
| XIV | Accessible light/dark UI | N/A | No UI in this feature's scope |
| XV | Docker-first self-hosting | Pass | No new infra; runs in existing `apps/api` container |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below, ruff/mypy gate carried into tasks.md |
| XVII | Backward-compatible public contracts | Pass | 003's existing endpoints (`POST /organizations`, `POST /projects`, etc.) are unchanged; new endpoints are additive; `ProjectMembership`'s new `role`/`approver` columns are additive with a safe default backfill (existing bootstrap rows get role MEMBER, no `approver`) |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL remains sole source of truth for membership/role/invitation state |
| XIX | Storage is S3-compatible by contract | N/A | No file storage in this feature |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute the required documentation; no ADR needed (no architecture change) |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/004-rbac-membership-invitations/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md         # Phase 1 output
├── quickstart.md         # Phase 1 output
├── contracts/            # Phase 1 output
└── tasks.md              # Phase 2 output (/speckit-tasks — not created by this command)
```

### Source Code (repository root)

```text
apps/api/src/agenith/
├── organizations/
│   ├── api/            # + role-assignment routes (extends 003's router)
│   ├── application/    # + assign_organization_role.py
│   ├── domain/         # + role enum extension (OWNER/ADMIN/MEMBER, was OWNER-only)
│   └── infrastructure/ # existing repository extended, not replaced
├── workspaces/
│   ├── api/             # + role-assignment routes
│   ├── application/     # + assign_workspace_role.py
│   ├── domain/          # + WorkspaceMembership entity (new)
│   └── infrastructure/  # + WorkspaceMembership repository (new)
├── projects/
│   ├── api/              # + role-assignment routes
│   ├── application/      # + assign_project_role.py
│   ├── domain/            # + role enum on Project membership, approver flag
│   └── infrastructure/    # existing ProjectMembership repository extended
└── memberships/
    ├── api/                 # dependencies.py extended: capability-matrix-aware checks
    ├── application/         # + propose_invitation.py, approve_invitation.py,
    │                        #   reject_invitation.py, accept_invitation.py,
    │                        #   cancel_invitation.py, revoke_membership.py,
    │                        #   expire_invitations.py (called at read/action time)
    ├── domain/               # + ProjectInvitation entity + state machine,
    │                        #   + capability_matrix.py (role → capability lookup, fail-closed)
    └── infrastructure/       # + ProjectInvitation repository,
                                + AuthorizationAuditEvent repository

apps/api/tests/
├── organizations/   # + role-assignment tests
├── workspaces/       # + WorkspaceMembership + role-assignment tests
├── projects/          # + role-assignment tests
└── memberships/        # + capability matrix, invitation lifecycle, audit trail tests

apps/api/migrations/versions/
└── <rev>_rbac_membership_invitations.py   # alters OrganizationMembership.role enum,
                                             # alters ProjectMembership (+role, +approver),
                                             # creates WorkspaceMembership, ProjectInvitation,
                                             # AuthorizationAuditEvent
```

**Structure Decision**: Extends the 4 existing tenancy modules from 003 in place
(`organizations`/`workspaces`/`projects`/`memberships`) rather than introducing a 5th module.
Invitations and the capability matrix live in `memberships` because they are authorization-lifecycle
concerns, not tenancy-structure concerns — consistent with `docs/architecture/ARCHITECTURE.md`'s
module list, which does not name a separate `invitations` module.

## Testing Strategy

Per Constitution XVI and this feature's FR-018/SC-001/SC-002, tests are required (not optional).
Minimum required scenarios, beyond standard positive-path CRUD:

1. **Fail-closed capability check**: a role/action combination not explicitly in the capability
   matrix is denied, not allowed (Edge Cases).
2. **Approval gate integrity**: an invitation cannot become access-granting without passing through
   an explicit PROJECT_MANAGER approval — proposing and approving are distinct, unskippable steps
   (SC-001).
3. **Last-owner guard**: an action that would leave an Organization with zero OWNERs is rejected
   (FR-003).
4. **Re-verification at acceptance**: an invitee whose Organization membership was revoked between
   invitation and acceptance is denied at acceptance time, not just at invitation time (FR-013).
5. **Expiry supersedes approval**: an approved-but-unaccepted invitation that ages past the expiry
   window becomes un-acceptable even though it was already approved (FR-014, US5 scenario 4).
6. **Revocation takes effect on next request**: consistent with 003's revocation guarantee, no
   proactive session termination required (FR-016, SC-004).

## Complexity Tracking

*No violations — table omitted.*
