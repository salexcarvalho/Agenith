# Implementation Plan: Ideas

**Branch**: `006-ideas` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/006-ideas/spec.md`

## Summary

Adds a new `ideas` backend module implementing the 8-state Idea lifecycle
(DRAFT→PROPOSED→IN_REVIEW→APPROVED→PLANNED→IN_EXECUTION→DONE, plus REJECTED/ARCHIVED terminals),
append-only lifecycle transition history, flat comments, and an inert `IdeaValidationArtifact`
extensibility point for a later AI-validation feature. Authorization reuses 004's Project
capability matrix (extended with Idea-specific capabilities), tenant isolation reuses 003/004's
`require_project_member` dependency chain. No new frontend work required by this feature's own
acceptance criteria beyond what 005's shell/i18n/theme infrastructure already provides for any
future UI built on top (API-first — UI consumption is implicitly a later concern, consistent with
003/004 shipping API-only).

## Technical Context

**Language/Version**: Python 3.13 (backend, unchanged).

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic (all reused). No new backend dependency —
the lifecycle state machine is plain Python, following 004's `invitation_state_machine.py` pattern.

**Storage**: PostgreSQL — 4 new tables: `Idea`, `IdeaTransition` (append-only), `IdeaComment`,
`IdeaValidationArtifact` (empty/inert in this feature). No Redis usage.

**Testing**: pytest + FastAPI TestClient against real PostgreSQL, following 002-005's established
pattern.

**Target Platform**: Linux server (Docker Compose), unchanged.

**Project Type**: Backend API feature (no new frontend UI required by this feature's acceptance
criteria).

**Performance Goals**: No new performance target — CRUD + state-machine logic over indexed foreign
keys, consistent with 003/004's baseline.

**Constraints**: FR-007 requires every lifecycle transition to have an identifiable human actor —
no system/background process may perform a transition. FR-012 requires atomic conflict resolution
for concurrent transition attempts.

**Scale/Scope**: 1 new backend module (`ideas`), 4 new tables, extends 004's capability matrix with
Idea-specific capabilities rather than inventing a parallel authorization mechanism.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | FR-007/FR-013/FR-014 explicitly prohibit any autonomous/AI-initiated lifecycle transition or task creation — this feature's core design constraint |
| III | Human-in-the-loop is a domain primitive | Pass | Every transition requires an identifiable actor (FR-007); FR-016 explicitly defers the general approval-policy engine to 013, scoping this feature's decision metadata correctly |
| IV | Tenant and project isolation | Pass | Reuses 004's `require_project_member`/capability-matrix dependency chain, extended with Idea capabilities |
| V | API-first architecture | Pass | Backend-only this feature; any future UI consumes the same contract |
| VI | Modular monolith before microservices | Pass | New `ideas` module fits the existing `docs/architecture/ARCHITECTURE.md` module list (`ideas` is explicitly named there) |
| VII | Domain rules do not depend on vendors | Pass | No vendor SDK |
| VIII | Administrator-governed AI | N/A | No AI provider call in this feature (FR-014) |
| IX | Agents and skills are controlled capabilities | N/A | Not applicable |
| X | Data changes are migration-first | Pass | All 4 tables via Alembic migration |
| XI | Security by default | Pass | Server-side authorization on every endpoint (FR-008), no client-trusted role/capability claims |
| XII | Auditability and traceability | Pass | `IdeaTransition` (append-only, FR-007) and comment edit/delete markers (FR-011) satisfy this directly |
| XIII | i18n from first UI implementation | N/A | No UI in this feature's scope |
| XIV | Accessible light/dark UI | N/A | No UI in this feature's scope |
| XV | Docker-first self-hosting | Pass | No new infra |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | New module, no existing contract touched |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for Idea/transition/comment state |
| XIX | Storage is S3-compatible by contract | N/A | No file attachments in this feature (008's scope) |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/006-ideas/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/ideas/
├── api/            # routes: idea CRUD, lifecycle transitions, comments, activity history
├── application/    # create_idea.py, update_idea.py, transition_idea.py, add_comment.py,
│                   # edit_comment.py, delete_comment.py, get_activity_history.py
├── domain/         # entities.py (Idea, IdeaTransition, IdeaComment dataclasses),
│                   # lifecycle_state_machine.py (valid transition graph, mirrors 004's
│                   # invitation_state_machine.py pattern), errors.py
└── infrastructure/ # models.py (4 ORM models), repository.py

apps/api/tests/ideas/
├── test_create_idea.py
├── test_lifecycle_transitions.py
├── test_comments.py
├── test_activity_history.py
└── test_tenant_isolation.py

apps/api/migrations/versions/
└── <rev>_ideas_tables.py
```

**Structure Decision**: New `ideas` module (matches `docs/architecture/ARCHITECTURE.md`'s named
module list), authorization delegated to 004's `memberships` module rather than reimplemented —
`ideas/api/dependencies` (if needed beyond direct reuse) only adds Idea-specific capability checks
on top of 004's existing `require_project_member`.

## Testing Strategy

Per Constitution XVI and FR-007/FR-012, tests are required. Minimum scenarios beyond standard
positive-path CRUD:

1. **No transition without identifiable actor**: every `IdeaTransition` row requires a non-null
   actor; attempting a transition without a valid authenticated session is impossible by
   construction (SC-001).
2. **Invalid transition rejection**: every non-adjacent state pair (e.g., DRAFT→APPROVED directly)
   is rejected — a representative matrix test, not just the happy path (SC-002).
3. **Terminal state immutability**: REJECTED/ARCHIVED/DONE reject any further transition attempt.
4. **Concurrent transition race**: two simultaneous conflicting transition attempts on the same
   Idea — only one succeeds, the second is evaluated against the resulting state and rejected if
   invalid (FR-012).
5. **Comment edit/delete leaves a history trace**: editing or deleting a comment does not silently
   rewrite the activity history (FR-011).
6. **Tenant isolation**: a user with no Project membership gets a non-enumerating denial on every
   Idea/comment/history read and write (FR-017, matching 003/004's established pattern).
7. **Revoked-author retention**: an Idea's history and authorship attribution survive the author's
   Project membership being revoked (FR-018).

## Complexity Tracking

*No violations — table omitted.*
