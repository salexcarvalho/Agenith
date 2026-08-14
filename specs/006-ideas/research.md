# Research: Ideas

## Decision 1: Lifecycle state machine as code, mirroring 004's pattern

**Decision**: `ideas/domain/lifecycle_state_machine.py` — a static, in-code transition graph
(from-state → set of valid to-states), validated by a domain function, no workflow library.

**Rationale**: Directly mirrors 004's `invitation_state_machine.py` (6-state invitation lifecycle),
already an established, tested pattern in this codebase. The Idea lifecycle is a fixed 8-state graph
defined exhaustively in PRD §10 — no runtime configurability requirement exists, so a database-driven
transition table would be premature (same reasoning as 004's research.md Decision 4 for the
capability matrix).

**Alternatives considered**: A workflow/state-machine library (e.g., `transitions`) — rejected as
unnecessary dependency for an 8-state graph with straightforward guard clauses (terminal-state
rejection, adjacency-only transitions).

## Decision 2: Idea capabilities extend 004's capability matrix, not a parallel authorization system

**Decision**: `ideas` application-layer use cases call into 004's `memberships/domain/capability_matrix.py`
(extended with new capabilities like `idea:create`, `idea:transition`, `idea:comment`) rather than
building Idea-specific role logic.

**Rationale**: 004 was explicitly designed (per its own research.md/data-model.md) as the
extension point for capability-based authorization; introducing a second authorization mechanism
for Ideas would fragment Constitution IV's enforcement into two systems reviewers would have to
reason about separately. Since 004 is provisional (not yet human-reviewed), this creates a
documented revalidation risk (see Assumptions in spec.md), but is still the correct design choice.

**Alternatives considered**: A separate `ideas`-local role/permission table — rejected, would
duplicate 004's Project role concept and risk drift between "what a PROJECT_MANAGER can do" in two
different places.

## Decision 3: `IdeaTransition` and comment-edit markers reuse the "append-only log" pattern, not a generic audit table

**Decision**: `IdeaTransition` rows are never updated or deleted (append-only); comment
edit/deletion is marked on the `IdeaComment` row itself (e.g., an `edited_at`/`deleted_at`
timestamp) rather than routed through 004's `AuthorizationAuditEvent` table.

**Rationale**: Matches 003/004's established precedent of scoping each audit-shaped table to its
own domain rather than centralizing into one shared audit table — `AuthorizationAuditEvent` is
scoped to authorization/RBAC/invitation events (004's research.md Decision 2), not Idea-domain
events. `IdeaTransition` already IS the audit trail for lifecycle decisions (FR-007); no secondary
audit write is needed.

**Alternatives considered**: Writing every Idea lifecycle transition to `AuthorizationAuditEvent`
in addition to `IdeaTransition` — rejected as redundant (the same fact recorded twice in two
tables) and inconsistent with 003/004's per-domain audit scoping precedent.

## Decision 4: `IdeaValidationArtifact` is a genuinely separate, empty table in this feature

**Decision**: `IdeaValidationArtifact` (FR-015's extensibility point) is created by this feature's
migration but no application code in this feature ever writes to it — it exists purely as schema,
consumed starting only when a later AI-validation feature (010+) is built.

**Rationale**: FR-015 explicitly requires the extensibility point to exist without requiring a
schema redesign later; creating the table now (rather than deferring table creation to the later
feature) means that later feature's migration is purely additive (new columns/indexes on an
existing table, or a new related table referencing `IdeaValidationArtifact`), never a breaking
migration on `Idea` itself.

**Alternatives considered**: Deferring the table entirely to the AI-validation feature — rejected
because FR-015 explicitly asks this feature to establish the extensibility point structurally, and
because it's cheap to do now (one empty table) versus a coordination cost later.

## Decision 5: No new backend dependency

**Decision**: Zero new PyPI packages — plain Python + SQLAlchemy, following every prior feature's
established pattern in this codebase.

**Rationale**: Nothing in this feature's scope (CRUD, state machine, comments, activity-history
aggregation) requires a new library; activity history is a straightforward `UNION`-style query or
in-application merge of `IdeaTransition` and `IdeaComment` rows sorted by timestamp.

**Alternatives considered**: None seriously — this follows every prior feature's "no new dependency
unless genuinely needed" pattern (003, 004, 005 Decision 1).
