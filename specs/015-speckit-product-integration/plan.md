# Implementation Plan: SpecKit Product Integration

**Branch**: `015-speckit-product-integration` | **Date**: 2026-08-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/015-speckit-product-integration/spec.md`

## Summary

Adds a new `speckit` backend module (human-confirmed, `ARCHITECTURE.md` updated) implementing
`SpecKitContext` (point-in-time snapshot assembly from 006/007's approved content),
`SpecKitDraftSuggestion` (012 agent-assistance, GENERATE-only), and `SpecKitExport` (final,
versioned artifact gated by 013's `check_policy()` at INTERNAL_WRITE risk class). This is the first
feature to call 013's policy-check as a real production caller rather than 013's own internal test
trigger — proving the decoupled design (013's research.md Decision 2) works end-to-end. Produces no
Claude Code execution, no `/speckit.tasks` invocation, no autonomous implementation of any kind
(FR-014, a hard structural boundary).

## Technical Context

**Language/Version**: Python 3.13 (backend), TypeScript/React 18+ (frontend Web) — both unchanged.

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, 012's agent-run infrastructure, 013's
`check_policy()` (all reused). No new backend dependency — context assembly is structured data
copying (denormalization for the snapshot guarantee, FR-003), not requiring a templating engine
beyond simple string formatting for Markdown-shaped output.

**Storage**: PostgreSQL — 3 new tables: `SpecKitContext`, `SpecKitDraftSuggestion`, `SpecKitExport`.
No Redis usage — contexts and exports are durable, versioned artifacts.

**Testing**: pytest + FastAPI TestClient (backend, reusing 002-014's pattern); Vitest + React
Testing Library (frontend, reusing 005/009/012's pattern).

**Target Platform**: Linux server (Docker Compose, backend) + browser (Web, context builder/export
UI) — both unchanged.

**Project Type**: Web application feature — both backend API and frontend Web UI required (context
selection and export review are inherently interactive, human-facing flows).

**Performance Goals**: No new performance target — context assembly is bounded by a Project's
Idea/Task count (already-established scale), export production is a synchronous write.

**Constraints**: FR-003/FR-013 require true snapshot immutability — `SpecKitContext` and
`SpecKitExport` content MUST be denormalized copies, never live joins that could silently change.
FR-007 requires export creation have exactly one path, all of which flow through
`check_policy()` — no shortcut endpoint.

**Scale/Scope**: 1 new backend module (`speckit`), 1 new frontend feature area (context
builder/export review/history), calls into 012 (agent assistance) and 013 (export approval) without
modifying either.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | FR-005 requires explicit acceptance of any AI-suggested content; FR-014 hard-excludes any autonomous implementation path |
| III | Human-in-the-loop is a domain primitive | Pass | FR-008 blocks final export until human approval via 013 |
| IV | Tenant and project isolation | Pass | FR-015 non-enumeration; contexts/exports scoped to Project |
| V | API-first architecture | Pass | Context builder/export UI consumes a versioned backend API |
| VI | Modular monolith before microservices | Pass | `speckit` matches `docs/architecture/ARCHITECTURE.md`'s newly-added named module list (human-confirmed, verified via the edit made this session) |
| VII | Domain rules do not depend on vendors | Pass | No vendor SDK; output is structured text, not tied to a specific external SpecKit implementation detail |
| VIII | Administrator-governed AI | Pass | Draft assistance still routes through 012's administrator-governed agent/model catalog (010/011) |
| IX | Agents and skills are controlled capabilities | Pass | Reuses 012's fixed catalog as-is, introduces no new agent/skill |
| X | Data changes are migration-first | Pass | 3 new tables via Alembic migration |
| XI | Security by default | Pass | FR-007's mandatory policy-check-before-export is fail-closed by construction (013's own HUMAN_REQUIRED default for INTERNAL_WRITE applies unless explicitly configured otherwise) |
| XII | Auditability and traceability | Pass | FR-011 requires every export traceable to its authorizing approval decision |
| XIII | i18n from first UI implementation | Pass | Context builder/export UI text sourced from 005's translation catalog |
| XIV | Accessible light/dark UI | Pass | UI reuses 005's theme system |
| XV | Docker-first self-hosting | Pass | No new infra |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | New module; 012/013's existing endpoints unchanged |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for context/suggestion/export state |
| XIX | Storage is S3-compatible by contract | N/A | Export artifacts are stored as structured text in this feature's own tables, not as uploaded files (008 not a dependency; a future feature could add file-download packaging on top without this feature needing to build it now) |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation; `ARCHITECTURE.md` itself updated as part of this feature's human-confirmed scope decision |

**0 violations. No Complexity Tracking entries required.** The `ARCHITECTURE.md` module addition is
a human-confirmed, explicitly-flagged architecture change (not a silent one), consistent with the
`prepare-features` skill's requirement to ask before accepting a new architecture-level change.

## Project Structure

### Documentation (this feature)

```text
specs/015-speckit-product-integration/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/speckit/
├── api/            # routes: context build/get, draft-assistance request, export request/list/get,
│                   # export history
├── application/    # build_context.py, request_draft_assistance.py, accept_draft_suggestion.py,
│                   # request_export.py (calls 013's check_policy), finalize_export.py (called
│                   # on approval), get_export_history.py
├── domain/         # entities.py (SpecKitContext, SpecKitDraftSuggestion, SpecKitExport),
│                   # errors.py (`ContentNotApproved`, `ExportNotApproved`),
│                   # snapshot.py (denormalization helper ensuring FR-003/FR-013's immutability)
└── infrastructure/ # models.py (3 tables), repository.py

apps/api/tests/speckit/

apps/api/migrations/versions/
└── <rev>_speckit_tables.py

apps/web/src/features/speckit/
├── ContextBuilder.tsx
├── DraftAssistancePanel.tsx
├── ExportReview.tsx
├── ExportHistory.tsx
└── i18n/messages.ts
```

**Structure Decision**: One new backend module (`speckit`), matching the human-confirmed
`ARCHITECTURE.md` addition. `snapshot.py` is the single point where denormalization happens for
both `SpecKitContext` assembly and `SpecKitExport` finalization, so the immutability guarantee
(FR-003/FR-013) has one implementation, not two independently-maintained copies of the same logic.

## Testing Strategy

Per Constitution II/III/XI/XII and FR-002/FR-005/FR-007/FR-013/FR-014, tests are required. Minimum
scenarios beyond standard positive-path CRUD:

1. **Approved-content-only inclusion**: non-approved Idea/Task content is excluded from context
   assembly (FR-002, SC-001).
2. **Snapshot immutability**: a context's content is unaffected by later changes to the underlying
   Idea/Task data (FR-003).
3. **Draft suggestion requires explicit acceptance**: agent-suggested content never becomes part of
   a context without an explicit accept action (FR-005, SC-003).
4. **Drafting-assistance failure resilience**: a failed/unavailable agent-assistance request does
   not block subsequent export of member-authored content (FR-006).
5. **Mandatory policy-check-before-export**: a structural test (reflection over export-creation code
   paths) confirms every path calls `check_policy()` before producing an artifact — no bypass exists
   (FR-007, FR-008, SC-002).
6. **Export-approval-produces-artifact**: approval via 013 results in exactly one finalized export
   matching the original request-time snapshot, even if underlying data changed since (FR-009, Edge
   Cases).
7. **Export-rejection-produces-nothing**: rejection produces no artifact, context remains available
   for resubmission (FR-010).
8. **Export traceability**: every finalized export links to its authorizing `ApprovalRequest`
   (FR-011).
9. **Historical export immutability**: repeated retrieval of a historical export returns
   byte-identical content (FR-013, SC-004).
10. **No autonomous-implementation surface**: a structural test confirms no code path in this module
    invokes Claude Code execution, `/speckit.tasks`, or any implementation action (FR-014, SC-005).
11. **Tenant isolation**: non-enumerating denial for unauthorized context/export/history access
    (FR-015).

## Complexity Tracking

*No violations — table omitted.*
