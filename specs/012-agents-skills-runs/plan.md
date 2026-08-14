# Implementation Plan: Agents, Skills & Runs

**Branch**: `012-agents-skills-runs` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/012-agents-skills-runs/spec.md`

## Summary

Adds a new `agents` backend module implementing the fixed 11-agent built-in catalog (versioned,
code-defined — not database-editable, consistent with FR-002's no-arbitrary-creation guarantee),
`AgentEnablement` (Project-scoped), `AgentRun`/`Step`/`Artifact` (observable execution model), and a
minimal per-Project memory-read hook. Every run is structurally limited to READ/GENERATE risk
classes (FR-014) — no write-capable application-layer function exists in this module at all, making
the restriction impossible to violate by omission rather than by a runtime policy check. Runs invoke
011's gateway and link to `AiUsageRecord` via its existing `run_id` structural hook. A minimal run-
timeline Web UI is required (backlog acceptance baseline "runs are inspectable end-to-end").

## Technical Context

**Language/Version**: Python 3.13 (backend), TypeScript/React 18+ (frontend Web) — both unchanged.

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, 011's gateway/adapters (all reused). No new
backend dependency — the fixed agent/skill catalog is plain Python data (a registry module, mirroring
010's `provider_registry.py` pattern), not a new templating/workflow engine; orchestration logic
(Story 3's delegation) is a direct function call from the Orchestrator's skill implementation to a
target agent's skill implementation, not a message-queue or actor-framework dependency, since this
feature's runs are synchronous-enough in scope (no long-running background execution model is
required by any acceptance scenario).

**Storage**: PostgreSQL — 4 new tables: `AgentEnablement`, `AgentRun`, `Step`, `Artifact`. The
`Agent`/`Skill` catalog itself is code-defined (a versioned registry, like 010's provider registry),
not a database table — consistent with FR-001/FR-002's "fixed, versioned, not user-creatable"
requirement being enforced by there being no write path, not by a role check on a table. No Redis
usage for this feature's synchronous run model.

**Testing**: pytest + FastAPI TestClient (backend, reusing 002-011's pattern); Vitest + React Testing
Library (frontend, reusing 005/009's pattern).

**Target Platform**: Linux server (Docker Compose, backend) + browser (Web, run timeline UI) — both
unchanged.

**Project Type**: Web application feature — both backend API and frontend Web UI required (like 009;
unlike 006/007/008/010/011's backend-heavier scope), since the run timeline is a core acceptance
criterion, not an optional add-on.

**Performance Goals**: No new hard performance target — run execution latency is dominated by 011's
gateway/provider latency, outside this feature's control.

**Constraints**: FR-014 requires the READ/GENERATE boundary be structural (enforced by the absence of
any write function), not merely tested — this shapes the module's own internal design, not just its
API surface. FR-012/FR-013 require delegation to never exceed the original requester's permissions
or bypass Project-level enablement.

**Scale/Scope**: 1 new backend module (`agents`: catalog registry + enablement + run/step/artifact),
1 new frontend feature area (run timeline UI), extends 004's capability matrix.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | FR-015 — all output is advisory, no automatic application to domain entities anywhere in this feature |
| III | Human-in-the-loop is a domain primitive | Pass | This feature is the direct implementation boundary of "advisory unless a later approved action is invoked" — the "later approved action" is explicitly out of scope here (013+) |
| IV | Tenant and project isolation | Pass | FR-011 non-enumeration, FR-016 structural per-Project memory isolation |
| V | API-first architecture | Pass | Run timeline UI consumes a versioned backend API |
| VI | Modular monolith before microservices | Pass | `agents` matches `docs/architecture/ARCHITECTURE.md` line 60's named module list (verified via grep); skills/runs/memory-hooks live inside it, no separate module invented for them |
| VII | Domain rules do not depend on vendors | Pass | Agent/skill registry and run orchestration have no provider-specific logic — all provider interaction is delegated to 011's adapters |
| VIII | Administrator-governed AI | Pass | Agent/skill enablement is a Project/Workspace/Organization-role-gated administrative action (FR-003), and every run still ultimately routes through 010/011's administrator-governed catalog/gateway |
| IX | Agents and skills are controlled capabilities | Pass | This feature is the direct implementation of this principle — FR-001/FR-002 make the catalog fixed, versioned, code-defined, never end-user-created |
| X | Data changes are migration-first | Pass | 4 new tables via Alembic migration |
| XI | Security by default | Pass | FR-014's structural write-prohibition is itself a fail-closed security default — there is no write capability to misconfigure |
| XII | Auditability and traceability | Pass | FR-018 audits enable/disable/run-start; FR-010/FR-017 make full run timelines and context summaries inspectable |
| XIII | i18n from first UI implementation | Pass | Run timeline UI text sourced from 005's translation catalog |
| XIV | Accessible light/dark UI | Pass | Run timeline UI reuses 005's theme system |
| XV | Docker-first self-hosting | Pass | No new infra |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | New module, no existing contract touched |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for enablement/run/step/artifact state; catalog itself is code (versioned via source control, not a runtime-mutable table) |
| XIX | Storage is S3-compatible by contract | N/A | No file storage touched — Artifacts store content inline/as structured data in this feature, not as uploaded files (008 not a dependency) |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/012-agents-skills-runs/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/agents/
├── api/                # routes: enablement CRUD, run start/list/get, step/artifact read
├── application/         # enable_agent.py, disable_agent.py, start_run.py, execute_step.py,
│                       # get_run_timeline.py, build_project_context.py (memory-read hook)
├── domain/              # catalog.py (fixed Agent/Skill registry, 11 agents, research.md
│                       # Decision 1), entities.py (AgentEnablement, AgentRun, Step, Artifact),
│                       # errors.py (`AgentNotEnabled`, `DelegationTargetNotEnabled`),
│                       # orchestrator.py (delegation-suggestion logic, Story 3, read-only —
│                       # calls other agents' skill functions directly, no write path anywhere
│                       # in this file or any file it calls)
└── infrastructure/      # models.py (4 tables), repository.py

apps/api/tests/agents/

apps/api/migrations/versions/
└── <rev>_agents_runs_tables.py

apps/web/src/features/agents/
├── AgentCatalogList.tsx     # enable/disable UI
├── RunTimeline.tsx           # step-by-step run inspection
├── StartRunForm.tsx
└── i18n/messages.ts
```

**Structure Decision**: One new backend module (`agents`), matching `ARCHITECTURE.md`. The
catalog (`catalog.py`) is deliberately code, not a database table — this is the structural
enforcement mechanism for FR-002 (no arbitrary creation): there is no `INSERT INTO agents` path to
even attempt. `orchestrator.py` is isolated from the write-capable application layer entirely,
since no write-capable functions exist in this module (FR-014) — there is nothing for delegation to
escalate into.

## Testing Strategy

Per Constitution IX/XI/XII and FR-002/FR-012/FR-014/FR-016, tests are required. Minimum scenarios
beyond standard positive-path CRUD:

1. **No write capability exists**: a structural test (e.g., reflection over the `agents` module's
   application-layer functions) confirms none perform an INSERT/UPDATE/DELETE against any table
   outside this module's own 4 tables (FR-014, SC-001) — a stronger guarantee than a behavioral test
   alone.
2. **Catalog immutability**: no API endpoint exists that creates/modifies a catalog Agent/Skill
   entry (FR-002) — confirmed by the absence of such a route, not just a 404 test.
3. **Enablement gates run start**: starting a run against a disabled/never-enabled agent is rejected
   (FR-004).
4. **Disable doesn't abort in-flight runs**: a run started before disablement completes normally
   (FR-005).
5. **Delegation permission boundary**: an Orchestrator-delegated sub-step never exceeds the original
   requester's Project-role permissions (FR-012).
6. **Delegation respects enablement**: delegation to a non-enabled agent is unavailable (FR-013).
7. **Cross-project memory isolation**: a run in Project A never reads Project B's memory, verified
   with multi-Project fixtures (FR-016, SC-003).
8. **Full timeline inspectability**: every started run's request/agent/model/context-summary/
   artifacts/cost/outcome is readable by any authorized Project member, during and after execution
   (FR-010, SC-002).
9. **Tenant isolation**: non-enumerating denial for unauthorized run/enablement access (FR-011).
10. **Audit completeness**: every enable/disable/run-start produces an audit entry (FR-018, SC-004).

## Complexity Tracking

*No violations — table omitted.*
