# Implementation Plan: Boards & Tasks

**Branch**: `007-boards-tasks` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/007-boards-tasks/spec.md`

## Summary

Adds a new `boards` backend module (Boards, Columns) and extends/adds a `tasks` module (Task,
TaskChecklistItem, TaskComment, TaskDependency, plus structural extensibility refs for
attachments/GitHub/Spec links). Task/checklist ordering uses fractional-position ranking for
concurrency-safe moves without full-table resequencing. Authorization reuses 004's capability
matrix (extended per 006/007's shared precedent), tenant isolation reuses 003/004's dependency
chain. Task-Idea linking reuses 006's `Idea` entity via a same-Project-only foreign key.

## Technical Context

**Language/Version**: Python 3.13 (backend, unchanged).

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic (all reused). No new backend dependency —
fractional-position ordering (research.md Decision 1) is a plain numeric/string column comparison,
no specialized library needed.

**Storage**: PostgreSQL — 7 new tables: `Board`, `Column`, `Task`, `TaskChecklistItem`,
`TaskComment`, `TaskDependency`, plus minimal `TaskAttachmentRef`/`TaskGithubRef`/`TaskSpecRef`
structural tables (inert, FR-015). No Redis usage.

**Testing**: pytest + FastAPI TestClient against real PostgreSQL, following 002-006's pattern.

**Target Platform**: Linux server (Docker Compose), unchanged.

**Project Type**: Backend API feature (no new frontend UI required by this feature's own
acceptance criteria, consistent with 006).

**Performance Goals**: No new performance target — CRUD + ordering logic over indexed foreign keys.

**Constraints**: FR-009 requires concurrency-safe movement/reordering without data loss; FR-012
requires cycle detection on dependency declaration (a graph traversal, bounded by Project-scoped
Task count, not expected to be a performance concern at this feature's scale).

**Scale/Scope**: 2 new modules-worth of tables (`boards` for Board/Column, `tasks` for
Task/checklist/comment/dependency/structural-refs), extends 004's capability matrix again
(following 006's precedent) rather than inventing a third authorization mechanism.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | FR-018 explicitly prohibits autonomous/AI-initiated Task creation, mirroring 006's FR-013 |
| III | Human-in-the-loop is a domain primitive | Pass | Every Task/Board mutation requires an identifiable actor (FR-005 reporter, FR-017 authorization) |
| IV | Tenant and project isolation | Pass | Reuses 004's capability-matrix dependency chain; FR-014 explicitly blocks cross-Project Idea links |
| V | API-first architecture | Pass | Backend-only this feature |
| VI | Modular monolith before microservices | Pass | `boards` and `tasks` both match `docs/architecture/ARCHITECTURE.md`'s named module list |
| VII | Domain rules do not depend on vendors | Pass | No vendor SDK; structural refs (FR-015) contain no GitHub/storage vendor logic yet |
| VIII | Administrator-governed AI | N/A | No AI in this feature |
| IX | Agents and skills are controlled capabilities | N/A | Not applicable |
| X | Data changes are migration-first | Pass | All 7+ tables via Alembic migration |
| XI | Security by default | Pass | Server-side authorization on every endpoint (FR-017) |
| XII | Auditability and traceability | Pass | FR-013's merged activity history (moves, checklist, comments, dependencies) satisfies this directly, mirroring 006's `IdeaTransition`/history pattern |
| XIII | i18n from first UI implementation | N/A | No UI in this feature's scope |
| XIV | Accessible light/dark UI | N/A | No UI in this feature's scope |
| XV | Docker-first self-hosting | Pass | No new infra |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | New modules, no existing contract touched |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for Board/Task/order state |
| XIX | Storage is S3-compatible by contract | N/A | `TaskAttachmentRef` is a structural hook only in this feature — no actual file storage/S3 adapter touched here (that's 008) |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/007-boards-tasks/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/boards/
├── api/            # routes: board CRUD, column CRUD/reorder
├── application/    # create_board.py, manage_columns.py
├── domain/         # entities.py (Board, Column), errors.py
└── infrastructure/ # models.py, repository.py

apps/api/src/agenith/tasks/
├── api/            # routes: task CRUD, move, checklist, comments, dependencies, activity
├── application/    # create_task.py, update_task.py, move_task.py, manage_checklist.py,
│                   # add_comment.py (mirrors 006's comment pattern), declare_dependency.py,
│                   # link_idea.py, get_activity_history.py
├── domain/         # entities.py (Task, TaskChecklistItem, TaskComment, TaskDependency),
│                   # ordering.py (fractional-position helper, research.md Decision 1),
│                   # errors.py (WipLimitExceeded, DependencyCycle, CrossProjectIdeaLink, etc.)
└── infrastructure/ # models.py (7 tables incl. structural refs), repository.py

apps/api/tests/boards/
apps/api/tests/tasks/

apps/api/migrations/versions/
└── <rev>_boards_tasks_tables.py
```

**Structure Decision**: Two modules (`boards`, `tasks`), both named in `ARCHITECTURE.md`.
`ordering.py` in `tasks/domain/` is shared by both Task-within-column and checklist-item ordering
(same fractional-position algorithm, two consumers) rather than duplicated logic.

## Testing Strategy

Per Constitution XVI and FR-009/FR-012, tests are required. Minimum scenarios beyond standard
positive-path CRUD:

1. **Multi-board isolation**: Tasks in one Board never appear as belonging to another (SC-001).
2. **Ordered, concurrency-safe movement**: a representative sequence of moves/reorders produces a
   correctly-ordered result; two simultaneous conflicting moves on the same Task — no data loss
   (SC-002, SC-003).
3. **WIP limit enforcement**: move into an at-capacity column is rejected (409), consistent with
   Clarifications Q1.
4. **Column-delete block**: deleting a column with Tasks is blocked, symmetric with 003's
   Workspace-archive-block test pattern.
5. **Dependency cycle rejection**: declaring a dependency that would create a cycle is rejected.
6. **Cross-Project Idea link rejection**: linking a Task to an Idea in a different Project is
   rejected (FR-014).
7. **No Task creation without a human reporter**: mirrors 006's FR-007 actor-required test pattern
   (SC-005).
8. **Tenant isolation**: non-enumerating denial for unauthorized Board/Task/comment/checklist
   access, matching 003/004/006's established pattern.

## Complexity Tracking

*No violations — table omitted.*
