# Implementation Plan: Brainstorm Web

**Branch**: `009-brainstorm-web` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/009-brainstorm-web/spec.md`

## Summary

Adds a new `brainstorm` backend module (`BrainstormCanvas`, `BrainstormCard`, `BrainstormEdge`) —
matching `ARCHITECTURE.md`'s named module list — plus a Web-only spatial canvas UI (pan/zoom, drag
positioning, edges). One canvas per Project. Cards reference 006's `Idea` entity (same-Project-only
foreign key, mirroring 007's Task-Idea link constraint). Comments/approval-history are not
duplicated storage: a card's "comments" resolve through its Idea reference to 006's existing
`IdeaComment`/lifecycle-transition data — no new comment table in this feature. AI validation
(PRD §9) is a structural hook only (`ai_validation_ref`, unpopulated), matching 006/007/008's
established pattern. Authorization reuses 004's capability matrix, extended with
canvas-scoped capabilities per the same precedent 006/007/008 each followed.

## Technical Context

**Language/Version**: Python 3.13 (backend), TypeScript/React 18+ (frontend Web) — both unchanged.

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic (backend, all reused). React, react-router
(005), 005's i18n/theme system (frontend, all reused). No new backend dependency. Frontend: canvas
pan/zoom/drag needs a rendering approach — plain SVG/CSS transforms is sufficient at this feature's
scale (small per-Project card counts, no freehand drawing per the explicit non-goal), so no new
canvas/whiteboard library dependency is introduced (matching the codebase-wide "no new dependency
unless genuinely needed" precedent from every prior feature's research.md).

**Storage**: PostgreSQL — 3 new tables: `BrainstormCanvas`, `BrainstormCard`, `BrainstormEdge`. No
Redis usage (layout persistence is durable state, not ephemeral).

**Testing**: pytest + FastAPI TestClient (backend, reusing 002-008's pattern); Vitest + React
Testing Library (frontend, reusing 005's first-introduced frontend test pattern).

**Target Platform**: Linux server (Docker Compose, backend) + browser (desktop/tablet Web, per
FR-001) — both unchanged.

**Project Type**: Web application feature — both backend API and frontend Web UI required (unlike
006/007/008 which were backend-only; this feature's own acceptance criteria require an interactive
canvas, consistent with the backlog brief's "Build the simplified web spatial canvas").

**Performance Goals**: No new hard performance target. Pan/zoom/drag are client-side interactions
with no server round-trip per FR-001 scenario 1; position/edge persistence is a normal CRUD write.

**Constraints**: FR-009 requires per-card (not whole-canvas) deterministic concurrency resolution;
FR-018 requires every core action to have a non-drag, keyboard-operable path.

**Scale/Scope**: 1 new backend module (`brainstorm`: Canvas/Card/Edge), 1 new frontend feature area
(canvas UI + filters + Idea-detail navigation), extends 004's capability matrix again.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | No autonomous card/edge creation; every action requires an identifiable authorized member (FR-015) |
| III | Human-in-the-loop is a domain primitive | Pass | AI validation is an inert structural hook (FR-014), not a functioning autonomous integration |
| IV | Tenant and project isolation | Pass | FR-003/FR-007 block cross-Project Idea references and cross-Project edges; reuses 004's capability-matrix dependency chain |
| V | API-first architecture | Pass | Canvas UI consumes a versioned backend API; no UI-only business logic |
| VI | Modular monolith before microservices | Pass | `brainstorm` matches `docs/architecture/ARCHITECTURE.md` line 54's named module list (verified via grep) |
| VII | Domain rules do not depend on vendors | Pass | No vendor SDK; AI hook (FR-014) contains no provider logic yet |
| VIII | Administrator-governed AI | N/A | No functioning AI integration in this feature |
| IX | Agents and skills are controlled capabilities | N/A | Not applicable |
| X | Data changes are migration-first | Pass | 3 new tables via Alembic migration |
| XI | Security by default | Pass | Server-side authorization on every endpoint (FR-015), non-enumeration (FR-016) |
| XII | Auditability and traceability | Pass | Card/edge creation carries creator+timestamp (Key Entities); no separate canvas audit table needed since comments/history route through 006's existing `IdeaTransition`/`IdeaComment` audit trail rather than duplicating it |
| XIII | i18n from first UI implementation | Pass | FR-017 requires all canvas UI text sourced from 005's translation catalog |
| XIV | Accessible light/dark UI | Pass | FR-018 requires keyboard-operable core interactions; canvas reuses 005's theme system for light/dark |
| XV | Docker-first self-hosting | Pass | No new infra |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | New module, no existing contract touched |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for canvas/card/edge state |
| XIX | Storage is S3-compatible by contract | N/A | No file storage touched by this feature |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/009-brainstorm-web/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/brainstorm/
├── api/            # routes: canvas get/layout-save, card CRUD/move, edge CRUD
├── application/    # get_or_create_canvas.py, create_card.py, move_card.py, remove_card.py,
│                   # create_edge.py, remove_edge.py, list_cards_filtered.py
├── domain/         # entities.py (BrainstormCanvas, BrainstormCard, BrainstormEdge),
│                   # errors.py (CrossProjectIdeaLink, CrossProjectEdge, etc.)
└── infrastructure/ # models.py (3 tables), repository.py

apps/api/tests/brainstorm/

apps/api/migrations/versions/
└── <rev>_brainstorm_tables.py

apps/web/src/features/brainstorm/
├── Canvas.tsx              # pan/zoom viewport, renders cards+edges
├── Card.tsx                # positioned card, drag handling
├── EdgeLayer.tsx            # SVG edge rendering
├── CanvasFilters.tsx        # basic filter controls
├── useCanvasLayout.ts       # position/edge persistence hook
└── i18n/messages.ts         # pt-BR/en-US strings, reusing 005's catalog pattern
```

**Structure Decision**: One new backend module (`brainstorm`), matching `ARCHITECTURE.md`. One new
frontend feature directory under `apps/web/src/features/`, consistent with 005's feature-oriented
frontend structure. No new `comments` module table — card comments are 006's `IdeaComment` accessed
through the card's Idea reference, avoiding a second parallel comment store (plan-level choice,
documented in research.md Decision 2).

## Testing Strategy

Per Constitution XVI and FR-003/FR-007/FR-009/FR-018, tests are required. Minimum scenarios beyond
standard positive-path CRUD:

1. **Canvas tenant isolation**: a canvas, its cards, and edges are never visible/reachable to a user
   without Project access, non-enumerating denial (SC-003, consistent with 002-008's pattern).
2. **Cross-Project Idea link rejection**: creating a card referencing an Idea from a different
   Project is rejected (FR-003, SC-002).
3. **Cross-Project edge rejection**: creating an edge between cards from different Projects' canvases
   is rejected server-side (FR-007, SC-002).
4. **Layout persistence round-trip**: positions/edges saved by one session are read back identically
   in a later session/by a different member (SC-001, FR-008).
5. **Per-card concurrency resolution**: two concurrent updates to the same card resolve
   deterministically (last-write-wins); concurrent updates to two different cards both apply
   independently (FR-009, SC-005).
6. **Card removal does not cascade to Idea**: removing a card leaves the underlying Idea unaffected
   (FR-005, Edge Cases).
7. **Filter correctness**: applying a filter hides non-matching cards without deleting/altering their
   data; clearing it restores them (FR-010, User Story 3).
8. **Keyboard-operable core actions**: add card, open card, filter, navigate-to-Idea are each
   completable without pointer drag (FR-018, SC-004).

## Complexity Tracking

*No violations — table omitted.*
