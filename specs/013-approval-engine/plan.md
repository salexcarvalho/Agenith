# Implementation Plan: Approval Engine

**Branch**: `013-approval-engine` | **Date**: 2026-08-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/013-approval-engine/spec.md`

## Summary

Adds a new `approvals` backend module (matching `ARCHITECTURE.md`'s named module list) implementing
`ApprovalPolicy` (scope + risk class → autonomy level), `ApprovalRequest`, and `ApprovalDecision`
(N-approval-capable schema, single-decision-finalizes in this feature's runtime logic). Provides a
`check_policy(risk_class, scope, action_context) -> PolicyOutcome` function any future feature calls
before a risk-classified action proceeds. Eligible-approver resolution reuses 004's
`ProjectMembership.approver` flag and PROJECT_MANAGER role as-is, with no new RBAC concept. Since no
skill in 012 is assigned above GENERATE risk, this feature's own tests exercise the policy-check and
approval lifecycle directly rather than through a real end-to-end agent action — the same
forward-building pattern 011 used for its gateway before 012 existed to call it.

## Technical Context

**Language/Version**: Python 3.13 (backend, unchanged). Minimal frontend: a pending-approvals
inbox/decision UI (Story 3 requires a human to actually review and decide) — smaller surface than
009/012, comparable to 010's admin panel.

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic (all reused). No new dependency — policy
resolution is plain lookup logic (scope + risk class → stored or default autonomy level), no rules-
engine library needed at this feature's scope (a 4-level × 6-class matrix is a small, enumerable
space, not a candidate for a general rules engine).

**Storage**: PostgreSQL — 3 new tables: `ApprovalPolicy`, `ApprovalRequest`, `ApprovalDecision`
(the last explicitly `(request_id, approver_id)`-keyed, not a single column, per FR-009's
N-approval-ready schema requirement). No Redis usage — policy/request state is durable governance
data.

**Testing**: pytest + FastAPI TestClient, following 002-012's pattern, exercising the policy-check
function directly (a minimal internal-trigger test path, mirroring 011's precedent) since no real
caller exists yet.

**Target Platform**: Linux server (Docker Compose, backend) + browser (Web, approval inbox UI) —
both unchanged.

**Project Type**: Backend-heavy feature with a minimal frontend (approval inbox/decision UI).

**Performance Goals**: No new performance target — policy lookup is a small indexed query, decision
recording is a normal write.

**Constraints**: FR-003 requires the DESTRUCTIVE/SECURITY_SENSITIVE floor be enforced at
configuration-write time (reject the write), not merely at read/resolution time — a stronger,
fail-closed-by-construction guarantee. FR-008's self-approval prohibition requires comparing the
deciding actor against the action's originating actor, which must be reliably captured in
`ApprovalRequest` at creation time.

**Scale/Scope**: 1 new backend module (`approvals`), 1 small new frontend feature area (approval
inbox), extends 004's capability matrix (policy-admin capability) — no change to 012's module
(012 remains unmodified; 013 is a standalone consultable service other features will call later).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | HUMAN_REQUIRED path always blocks until an explicit human decision (FR-006) |
| III | Human-in-the-loop is a domain primitive | Pass | This feature IS the direct implementation of this principle — FR-008's self-approval prohibition specifically protects the independence of the human check |
| IV | Tenant and project isolation | Pass | FR-014 non-enumeration; policies/requests scoped to Project (or Workspace/Organization per permitted scope) |
| V | API-first architecture | Pass | Approval inbox UI consumes a versioned backend API |
| VI | Modular monolith before microservices | Pass | `approvals` matches `docs/architecture/ARCHITECTURE.md` line 61's named module list (verified via grep) |
| VII | Domain rules do not depend on vendors | Pass | No vendor dependency; policy resolution is pure domain logic |
| VIII | Administrator-governed AI | Pass | Policy configuration is an administrator action gating what AI-driven actions may do |
| IX | Agents and skills are controlled capabilities | Pass | FR-015 keeps this feature from itself elevating any skill's risk class — it only builds the machinery that a future, separate decision would use |
| X | Data changes are migration-first | Pass | 3 new tables via Alembic migration |
| XI | Security by default | Pass | FR-003/FR-004's fail-closed floor and default; FR-008 self-approval prohibition |
| XII | Auditability and traceability | Pass | FR-010 requires rationale + audit entry for every decision; SUPERVISED logs reuse the same mechanism (Assumptions) |
| XIII | i18n from first UI implementation | Pass | Approval inbox UI text sourced from 005's translation catalog |
| XIV | Accessible light/dark UI | Pass | Approval inbox UI reuses 005's theme system |
| XV | Docker-first self-hosting | Pass | No new infra |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | New module, no existing contract touched; 012 is not modified |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for policy/request/decision state |
| XIX | Storage is S3-compatible by contract | N/A | No file storage touched |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/013-approval-engine/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/approvals/
├── api/            # routes: policy CRUD, request list/get, decision submit, internal-trigger
│                   # test endpoint for policy-check
├── application/    # set_policy.py, check_policy.py (the consultable function), decide_request.py,
│                   # cancel_request.py, resolve_eligible_approvers.py (queries 004's
│                   # ProjectMembership.approver + PROJECT_MANAGER)
├── domain/         # entities.py (ApprovalPolicy, ApprovalRequest, ApprovalDecision),
│                   # errors.py (`PolicyFloorViolation`, `SelfApprovalRejected`,
│                   # `RequestNotPending`), policy_matrix.py (4-level x 6-class defaults, FR-004)
└── infrastructure/ # models.py (3 tables), repository.py

apps/api/tests/approvals/

apps/api/migrations/versions/
└── <rev>_approvals_tables.py

apps/web/src/features/approvals/
├── PolicyConfigPanel.tsx
├── ApprovalInbox.tsx
└── i18n/messages.ts
```

**Structure Decision**: One new backend module (`approvals`), matching `ARCHITECTURE.md`. Kept
fully decoupled from `agents` (012) — `check_policy()` is a standalone function any module can call
with a risk class and scope, not a function embedded inside `agents`, so 012 does not need
modification for this feature to exist (consistent with 012's own note that risk-class escalation
is "a future spec-level decision" for whichever feature owns the action, not this one).

## Testing Strategy

Per Constitution III/XI/XII and FR-003/FR-006/FR-008/FR-009, tests are required. Minimum scenarios
beyond standard positive-path CRUD:

1. **Fail-closed floor enforcement**: attempting to configure AUTO/SUPERVISED for
   DESTRUCTIVE/SECURITY_SENSITIVE is rejected at write time (FR-003, SC-001).
2. **Fail-closed default**: an unconfigured risk class resolves to the correct safe default, not an
   undefined/permissive one (FR-004).
3. **Policy-check outcome correctness**: each of the 4 autonomy levels produces its documented
   outcome (proceed / proceed-with-log / blocked-pending-approval / blocked-unconditionally)
   (FR-005, User Story 2 all scenarios).
4. **Blocking semantics**: a HUMAN_REQUIRED-resolved check genuinely blocks (no path exists for the
   caller to proceed without a terminal decision) (FR-006, SC-002).
5. **Self-approval rejection**: the actor who initiated an action cannot decide its own request
   (FR-008, SC-003).
6. **Single-decision finalization + N-approval schema**: exactly one decision finalizes a request in
   this feature's runtime logic, while the schema accepts a second `ApprovalDecision` row without
   migration (FR-009, User Story 4).
7. **Rationale + audit requirement**: a decision without a rationale is rejected; every decision
   produces an audit entry (FR-010, SC-004).
8. **Cancellation hook**: a cancelled originating run/action transitions its pending request to
   `cancelled`, never left indefinitely pending (FR-012).
9. **Non-retroactive policy change**: an in-flight request's resolution is unaffected by a
   subsequent policy change (FR-013).
10. **Tenant isolation**: non-enumerating denial for unauthorized policy/request access (FR-014).

## Complexity Tracking

*No violations — table omitted.*
