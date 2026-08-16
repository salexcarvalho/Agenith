# Implementation Plan: User Account Lifecycle

**Branch**: `025-user-lifecycle` | **Date**: 2026-08-16 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/025-user-lifecycle/spec.md`

## Summary

Add an explicit, auditable account lifecycle (`active` / `inactive` / `deleted`) to the
existing `User` entity in the `identity` module, plus an Organization ownership-transfer
action in the `memberships` module. Deactivation and deletion are blocked whenever they
would leave any Organization with zero active OWNERs — enforced atomically at the database
layer via a row-locking check inside the same transaction as the state change, not only in
API validation. Deletion is self-service only (spec Clarification Q1); administrative action
is limited to deactivation, reusing the existing Organization ADMIN/OWNER capability model.
Every action extends the existing `AuthAuditEventModel` (identity) and
`AuthorizationAuditEventModel`-style trail (memberships) rather than introducing a parallel
audit mechanism.

## Technical Context

**Language/Version**: Python 3.11 (backend, FastAPI), TypeScript/React (web), unaffected mobile scope

**Primary Dependencies**: FastAPI, SQLAlchemy 2.0 ORM, Alembic migrations, existing `identity`/`memberships` modules — no new third-party dependency

**Storage**: PostgreSQL (system of record) — additive migration only, no Redis/object-storage involvement beyond existing session revocation already backed by Postgres `sessions` table

**Testing**: pytest (backend contract/RBAC/concurrency tests), Vitest (web), existing patterns in `apps/api/tests/identity` and `apps/api/tests/memberships`

**Target Platform**: Linux server (API), web browser (React) — mobile is out of scope per spec Assumptions (Organization-level administration already excluded from mobile per feature 019)

**Project Type**: web (FastAPI backend + React frontend), existing modular monolith

**Performance Goals**: Deactivation/session-termination completes within existing session-revocation latency envelope (SC-001: < 5s end-to-end, dominated by client round-trip, not server compute)

**Constraints**: Last-active-OWNER invariant must hold under concurrent requests (spec Edge Cases) — requires a `SELECT ... FOR UPDATE` style guard, not merely an API-level count-then-act check

**Scale/Scope**: Reuses existing `users`/`organization_memberships` tables; one additive column on `users`, one new nullable actor-tracking column, no new high-volume tables beyond audit events already scaled by prior features

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Spec-Driven Development** — PASS. spec.md (025) exists and is validated; this plan precedes any implementation.
- **II. Humans own project decisions** — PASS. No AI-autonomous task creation; deletion is explicitly self-service only per spec Clarification Q1 so a human always controls their own irreversible action.
- **III. Human-in-the-loop domain primitive** — N/A. Lifecycle actions are direct user/admin actions, not AI-suggested or approval-engine-routed; existing Approval Engine escalation is explicitly preserved unchanged for pending approvals referencing a deactivated user (spec Edge Cases).
- **IV. Tenant and project isolation** — PASS. The last-active-OWNER check and administrative deactivation are scoped server-side to the Organizations the actor actually administers; no cross-tenant reads introduced.
- **V. API-first architecture** — PASS. All lifecycle logic lives in `identity`/`memberships` application services behind FastAPI routes; web UI calls the same contracts mobile could reuse later.
- **VI. Modular monolith** — PASS. Extends existing `identity` and `memberships` modules; no new service/module boundary.
- **VII. Domain rules vendor-independent** — PASS. No vendor SDK involved.
- **X. Data changes are migration-first** — PASS. New column(s) via Alembic migration, additive only.
- **XI. Security by default** — PASS. Deletion requires distinct typed confirmation (spec Assumptions); anonymization removes password hash and terminates sessions; no secret ever returned to client.
- **XII. Auditability and traceability** — PASS. FR-006/FR-012 mandate an audit entry for every lifecycle action, written before anonymization for deletion.
- **XIII. Internationalization** — PASS. All new UI strings (deactivate/reactivate/delete/transfer dialogs, blocked-action messages) ship with `en-US` and `pt-BR` keys per Definition of Done.
- **XIV. Accessible light/dark UI** — PASS. New settings screens/dialogs reuse the existing design-system components documented in `apps/web/src/design-system.md` (feature 023).
- **XVI. Quality gates** — PASS. Plan includes RBAC negative-path tests and a concurrency test for the last-OWNER invariant (Edge Cases → SC-003).
- **XVII. Backward-compatible contracts** — PASS. New endpoints only; no existing endpoint's request/response shape changes except `GET /organizations/{id}/members` gaining an additive `lifecycle_state` field (non-breaking).

No violations requiring justification. Complexity Tracking table omitted.

## Project Structure

### Documentation (this feature)

```text
specs/025-user-lifecycle/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md         # Phase 1 output
├── quickstart.md         # Phase 1 output
├── contracts/            # Phase 1 output
└── tasks.md              # Phase 2 output (/speckit-tasks, not this command)
```

### Source Code (repository root)

```text
apps/api/src/agenith/
├── identity/
│   ├── domain/
│   │   ├── entities.py            # User gains lifecycle_state, deactivated_by fields
│   │   └── errors.py              # + LastActiveOwnerError, AccountDeactivatedError, etc.
│   ├── application/
│   │   ├── deactivate_account.py  # new: self-service + administrative deactivation
│   │   ├── reactivate_account.py  # new
│   │   └── delete_account.py      # new: self-service deletion + anonymization
│   ├── infrastructure/
│   │   ├── models.py              # UserModel + lifecycle columns
│   │   ├── repository.py          # UserRepository: locking query for owner-count check
│   │   └── audit.py               # AuditEventType: + lifecycle event types
│   └── api/
│       └── router.py              # POST /auth/account/deactivate|reactivate|delete
├── memberships/
│   ├── application/
│   │   └── transfer_ownership.py  # new: atomic dual role-change
│   ├── domain/
│   │   └── entities.py            # AuthorizationAuditEventType: + OWNERSHIP_TRANSFERRED
│   └── api/
│       └── router.py              # POST /organizations/{id}/ownership-transfer
└── db/migrations/versions/
    └── 00XX_user_lifecycle_state.py

apps/web/src/features/
├── settings/
│   ├── AccountLifecycle.tsx       # new: deactivate/delete self-service UI
│   └── api/settingsClient.ts      # + deactivateAccount/reactivateAccount/deleteAccount
└── members/
    ├── OwnershipTransferDialog.tsx  # new
    └── api/membersClient.ts         # + transferOwnership, administrativeDeactivate
```

**Structure Decision**: Extends the two existing modules that already own this data
(`identity` for the account/session/audit primitives, `memberships` for
Organization roles) rather than introducing a new module — consistent with Constitution
VI (modular monolith, no new boundary without operational justification). Web-only frontend
change; mobile is explicitly out of scope (spec Assumptions).

## Complexity Tracking

*No Constitution violations — table omitted.*
