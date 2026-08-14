# Research: Project Memory

## Decision 1: Two distinct repository query methods, not one flexible method

**Decision**: `get_project_memory(project_id)` accepts only the calling Project's own id and has no
parameter for any other Project. A separate method, `get_granted_cross_project_memory(
target_project_id, source_project_id)`, is the ONLY path to cross-project data, and internally
requires an active `MemoryAccessGrant` row before returning anything.

**Rationale**: FR-005 requires cross-project isolation be structural, not policy-checked — having
two narrowly-scoped methods instead of one flexible `get_memory(project_id, allow_cross_project=
bool)` method means there is no flag to accidentally leave `True`, no query to accidentally
construct without the grant check. This mirrors 012's own precedent (Decision in 012's data-model.md:
"no cross-project query path exists" for its own memory-read hook) extended into this feature's
fuller implementation.

**Alternatives considered**: A single method with a grant-check parameter — rejected as introducing
a code path that, while currently always grant-checked, creates a latent risk that a future caller
passes an unchecked value; two methods make the distinction visible at every call site.

## Decision 2: Grant is a presence/absence permission record, not a per-action approval

**Decision**: `MemoryAccessGrant` existing (with `revoked_at IS NULL`) IS the authorization — there
is no separate "pending approval" state, no routing through 013's `ApprovalRequest` machinery.

**Rationale**: Documented in spec.md's Input/Assumptions — granting visibility between two Projects
is architecturally a standing permission decision (like 010's Workspace override permission), not a
risk-classified AI action being approved per-invocation (013's domain). The administrator who
creates the grant IS the human decision-maker; there is nothing further to approve. This also keeps
014 decoupled from 013 in the same way 013 kept itself decoupled from 012 (013's research.md Decision
2) — each feature's core mechanism is independently testable.

**Alternatives considered**: Routing grant creation through 013's `check_policy()` under a new
"grant management" risk class — rejected as forcing an administrative/configuration action through
a machine meant to gate AI-driven actions, conflating two different kinds of "approval" that PRD
§14 and §16 describe as separate concerns.

## Decision 3: No vector/embedding/semantic-search dependency

**Decision**: `MemoryRecord` retrieval is plain relational filtering (by Project, by age/retention,
by grant), not semantic similarity search. No embedding-generation or vector-database dependency is
introduced.

**Rationale**: No acceptance scenario requires "find memory similar to X" — retrieval is
Project-scoped listing, consistent with PRD §16's framing (isolation and authorization, not search
quality) and the backlog's explicit non-goal ("global semantic memory across all tenants," "training
foundation models"). A future feature could add embeddings on top of this table without requiring
this feature to anticipate that need now (codebase-wide "no premature complexity" precedent, same
reasoning as 012's Decision 2 on background job queues).

**Alternatives considered**: pgvector extension + embedding generation at write time — rejected as
solving a retrieval-quality problem no requirement in this feature actually poses; would also
introduce a new AI-provider dependency (embedding calls) this feature's scope doesn't call for.

## Decision 4: No new dependency

**Decision**: No new backend or frontend package is introduced.

**Rationale**: Memory storage/retrieval/grants/retention are all plain relational CRUD and query
logic (Decisions 1-3). Frontend admin panels reuse 010/013's established patterns.

**Alternatives considered**: N/A — no candidate dependency met a genuine unmet need.
