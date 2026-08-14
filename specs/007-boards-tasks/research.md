# Research: Boards & Tasks

## Decision 1: Fractional-position (lexicographic rank string) ordering for Tasks/columns/checklist items

**Decision**: Task position within a column, column position within a Board, and checklist-item
position within a Task all use a sortable string/fractional rank column (e.g., a `LexoRank`-style
string, or a `numeric` column allowing midpoint insertion) rather than a plain sequential integer
requiring a full-table resequence on every insert/move.

**Rationale**: A plain integer position (`0, 1, 2, ...`) requires shifting every subsequent row's
position on insert/move — under concurrent moves (FR-009's explicit requirement), this creates a
much larger conflict surface (every row between old and new position is a potential concurrent
write target) than a fractional-rank approach, where moving one item only ever touches that item's
own row (its new rank is computed as a value between its neighbors). This directly serves FR-009's
concurrency-safety requirement with less contention, not just less code.

**Alternatives considered**: Plain integer position with full resequencing — rejected as
higher-contention under concurrent writes; a separate ordering microservice/library — rejected as
disproportionate infrastructure for an in-process ordering concern already solvable with a column
and comparison logic.

## Decision 2: Task-Idea link is a nullable FK with a same-Project CHECK, not a join table

**Decision**: `Task.idea_id` is a nullable FK directly on the `Task` table (not a many-to-many join
table), with an application-layer (not DB-CHECK-constraint) validation that the referenced Idea's
`project_id` matches the Task's own `project_id`.

**Rationale**: PRD §12 describes "links to Idea" as a reference, not a many-to-many relationship —
one Task originates from at most one Idea in this feature's scope (a Task can exist with zero Idea
links, per User Story 5's "optional" framing, but nothing in the spec asks for one Task linking to
multiple Ideas). A same-table CHECK constraint spanning two tables isn't expressible in standard
PostgreSQL without a trigger; application-layer validation (mirroring how 003/004 already enforce
cross-entity invariants like the last-owner guard) is simpler and consistent with this codebase's
established pattern of application-layer business-rule enforcement over DB triggers.

**Alternatives considered**: A DB trigger enforcing the same-Project constraint — rejected as
inconsistent with 003/004's established preference for application-layer enforcement of business
invariants (their own research.md/data-model.md never introduce triggers); a join table for
many-to-many — rejected, not requested by the spec (FR-014 describes a single optional reference).

## Decision 3: `TaskDependency` cycle detection via graph traversal at declaration time, no separate graph library

**Decision**: `declare_dependency.py` performs a bounded DFS/BFS over the Project's existing
`TaskDependency` edges when a new dependency is proposed, rejecting if the new edge would close a
cycle. No graph database or specialized library.

**Rationale**: Task dependency graphs within a single Project are expected to be small (dozens to
low hundreds of Tasks, not thousands), making an in-process traversal at write-time cheap and
sufficient — this is the same reasoning 006 applied to its lifecycle state machine (no library
needed for a bounded, well-understood graph problem at this scale).

**Alternatives considered**: A recursive CTE in PostgreSQL for cycle detection — viable alternative,
not rejected outright, but application-layer traversal is chosen for consistency with how validation
logic already lives in `domain`/`application` layers elsewhere in this codebase rather than being
pushed into SQL, and for easier unit testability (matching 004/006's `*_state_machine.py` pattern
of pure-Python, directly-testable domain logic).

## Decision 4: Structural extensibility refs (FR-015) are separate minimal tables, not JSON columns on Task

**Decision**: `TaskAttachmentRef`, `TaskGithubRef`, `TaskSpecRef` are each a minimal separate table
(id, task_id FK, created_at — no other columns yet), not a single `Task.external_refs jsonb` column.

**Rationale**: Mirrors 006's `IdeaValidationArtifact` decision exactly (research.md Decision 4
there) — a real table per extensibility point means each later feature (008/015/016) adds its own
columns/relations to its own table via a purely additive migration, never touching the core `Task`
table's schema at all. A single JSON blob column would require the later feature to parse/validate
unstructured JSON and wouldn't get real foreign-key/index support.

**Alternatives considered**: One `Task.external_refs jsonb` column for all three — rejected, loses
FK integrity and forces JSON-shape conventions to be established now for features not yet
specified, exactly the kind of premature design commitment structural-hooks-only was meant to avoid
(per this session's human decision on FR-015's scope).

## Decision 5: No new backend dependency

**Decision**: Zero new PyPI packages — plain Python + SQLAlchemy, following every prior feature's
pattern.

**Rationale**: Fractional-position ordering, cycle detection, and CRUD are all straightforwardly
implementable without a new library at this feature's scale (consistent with 003-006's Decision
"no new dependency" reasoning each time).

**Alternatives considered**: None seriously — established codebase-wide pattern.
