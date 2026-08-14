# Research: Agents, Skills & Runs

## Decision 1: Agent/Skill catalog is code, not a database table

**Decision**: `catalog.py` defines the 11 built-in agents and their skills as Python data
structures (name, description, skill list, risk class — always READ/GENERATE in this feature),
loaded at application startup. No `Agent`/`Skill` database table exists.

**Rationale**: FR-002 requires no mechanism exists for end-user agent/skill creation. Making the
catalog code (versioned via source control and code review, per PRD §13's "contributors propose
changes through repository workflow") makes this structurally true — there is no INSERT path to
even misuse. This mirrors 010's `provider_registry.py` precedent (a code-defined registry, not a
runtime-mutable provider table) applied to a closely analogous problem.

**Alternatives considered**: A database-backed catalog with an admin-only write endpoint —
rejected as introducing a write path that, however role-gated, contradicts PRD §13's explicit
"contributors propose changes through repository workflow" (i.e., changes go through code review
and deployment, not a runtime admin panel) and would need extra scrutiny to prove it can never be
reached by a non-privileged actor — a code-defined registry needs no such proof.

## Decision 2: Synchronous run execution, no background job/queue

**Decision**: A run's steps execute synchronously within the request handling the run-start call (or
a simple in-process async task for the duration of the HTTP request/SSE stream), not via a
background job queue (e.g., Celery/APScheduler).

**Rationale**: No acceptance scenario in this feature requires a run to survive past the
initiating request/session's connection lifetime, and 008's research.md already noted "no existing
job-scheduling infrastructure" in this codebase — introducing one here would be a bigger
architectural addition than this feature's own scope justifies. 011's gateway calls are already
`httpx`-async, so a run's steps can stream progress back over the same connection (consistent with
011's streaming support).

**Alternatives considered**: A background job queue for long-running multi-step runs — rejected as
premature; if a future feature needs runs to outlive a single request (e.g., very long
multi-agent workflows), that is a scaling concern to solve when it's actually needed, not
speculatively here (codebase-wide "no premature complexity" precedent).

## Decision 3: Orchestrator delegation is a direct function call, not a message bus

**Decision**: The Orchestrator's delegation logic (Story 3) calls a target agent's skill function
directly (in-process), passing the same permission/Project context it was given, rather than
publishing to an internal event bus or queue.

**Rationale**: FR-012 requires delegation never exceed the original requester's permissions — a
direct function call with explicit context-passing makes this trivially auditable (the call site
shows exactly what context was passed) versus a decoupled message-bus architecture where
permission-context propagation would need its own separate verification mechanism. Simpler and
strictly sufficient for this feature's synchronous execution model (Decision 2).

**Alternatives considered**: An internal pub/sub event bus for agent-to-agent communication —
rejected as unneeded architectural complexity for a feature whose orchestration need (PRD §13:
"may route... but does not gain permissions beyond the requesting context") is fully satisfiable
with direct calls.

## Decision 4: No new dependency

**Decision**: No new backend or frontend package is introduced by this feature.

**Rationale**: Catalog is plain Python data (Decision 1). Run execution is synchronous, reusing
011's existing `httpx`-based gateway (Decision 2). Orchestration is direct function calls (Decision
3). Frontend timeline UI reuses 005/009's established patterns (DOM-rendered list/detail views, no
new visualization library needed at this feature's scope).

**Alternatives considered**: N/A — no candidate dependency met a genuine unmet need.
