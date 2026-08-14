# Implementation Plan: Project Memory

**Branch**: `014-project-memory` | **Date**: 2026-08-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/014-project-memory/spec.md`

## Summary

Extends 012's `agents` backend module with `MemoryRecord` (provenance-tracked, Project-scoped),
`MemoryAccessGrant` (standing cross-project permission, presence/absence-as-state per 010's
override-permission precedent), and `MemoryRetentionPolicy`. Formalizes and extends 012's existing
minimal `build_project_context.py` memory-read hook into a full durable-storage/retrieval/grant/
retention system. Cross-project reads require an active `MemoryAccessGrant` and are always logged;
without one, no code path can return another Project's records (FR-005, structural isolation
mirroring 012's own FR-016 precedent).

## Technical Context

**Language/Version**: Python 3.13 (backend, unchanged). Minimal frontend: a grant management panel
(Story 3) and retention-policy/record-management UI (Story 4) — comparable in size to 010/013's
admin surfaces.

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic (all reused). No new dependency — memory
records are structured relational data (content + provenance columns), not requiring a vector-
search/embedding library at this feature's scope (no semantic-similarity retrieval is required by
any acceptance scenario; retrieval is Project-scoped listing/filtering, not semantic search — a
future feature could add embeddings on top of this table without this feature needing to build that
now).

**Storage**: PostgreSQL — 3 new tables: `MemoryRecord`, `MemoryAccessGrant`,
`MemoryRetentionPolicy`, all added to the existing `apps/api/src/agenith/agents/` module (human-
confirmed, no new top-level module). No Redis usage — memory is durable governance/context data.

**Testing**: pytest + FastAPI TestClient, following 002-013's pattern, with multi-Project fixtures
for isolation/grant testing (mirroring 012's own memory-isolation test precedent).

**Target Platform**: Linux server (Docker Compose, backend) + browser (Web, grant/retention admin
UI) — both unchanged.

**Project Type**: Backend-heavy feature with a minimal frontend (grant management, retention
config).

**Performance Goals**: No new performance target — retrieval is Project-scoped indexed queries.

**Constraints**: FR-005 requires cross-project isolation be structural (no query path exists without
a grant), not merely policy-checked — this shapes the repository layer's query interface itself
(no method accepts an arbitrary cross-project read without an explicit grant parameter). FR-011/
FR-012 require expiry/deletion enforcement apply uniformly across same-Project and grant-mediated
cross-Project retrieval — a single enforcement point, not two.

**Scale/Scope**: Extends the existing `agents` module (012) rather than creating a new one —
memory is the same module boundary as agent runs, per the human-confirmed architecture decision.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | Cross-project grants are an explicit human administrative action (FR-006), never automatic |
| III | Human-in-the-loop is a domain primitive | Pass | Grant creation/revocation are explicit human actions with immediate effect (FR-008) |
| IV | Tenant and project isolation | Pass | This feature is the direct implementation of PRD §16's isolation guarantee — FR-004/FR-005 make default isolation structural |
| V | API-first architecture | Pass | Grant/retention UI consumes a versioned backend API |
| VI | Modular monolith before microservices | Pass | Extends `agents`, matching `docs/architecture/ARCHITECTURE.md` (human-confirmed, no new module) |
| VII | Domain rules do not depend on vendors | Pass | No vendor dependency; memory storage/retrieval is plain domain logic |
| VIII | Administrator-governed AI | Pass | Grant/retention configuration follows the same administrator-governed pattern as 010/012's configuration surfaces |
| IX | Agents and skills are controlled capabilities | N/A | This feature does not touch the agent/skill catalog itself, only what context runs may read |
| X | Data changes are migration-first | Pass | 3 new tables via Alembic migration |
| XI | Security by default | Pass | FR-005's structural cross-project denial-by-default is a fail-closed default |
| XII | Auditability and traceability | Pass | FR-003 routes memory read/write events through 012's existing Step audit mechanism; FR-007 logs every grant-mediated cross-project read; FR-012 audits deletion |
| XIII | i18n from first UI implementation | Pass | Grant/retention UI text sourced from 005's translation catalog |
| XIV | Accessible light/dark UI | Pass | UI reuses 005's theme system |
| XV | Docker-first self-hosting | Pass | No new infra |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | Extends `agents` module's existing contract surface additively; 012's existing endpoints unchanged |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for memory/grant/retention state |
| XIX | Storage is S3-compatible by contract | N/A | Memory content is structured relational data in this feature, not file storage |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/014-project-memory/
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
├── api/                # ADDS: routes for memory record CRUD/retrieve, grant create/revoke/list,
│                       # retention policy CRUD
├── application/         # ADDS: record_memory.py, retrieve_memory.py (enforces FR-005's
│                       # structural isolation + grant-aware cross-project path + FR-011 expiry
│                       # filtering), create_grant.py, revoke_grant.py, set_retention_policy.py,
│                       # delete_memory_record.py
│                       # EXTENDS: build_project_context.py (012) now calls retrieve_memory.py
│                       # instead of its own minimal inline read
├── domain/              # ADDS: entities.py additions (MemoryRecord, MemoryAccessGrant,
│                       # MemoryRetentionPolicy), errors.py additions (`NoActiveGrant`,
│                       # `CrossProjectWriteRejected`)
└── infrastructure/      # ADDS: models.py additions (3 tables), repository.py additions —
                        # `get_project_memory(project_id)` has NO parameter accepting an
                        # arbitrary other project_id; `get_granted_cross_project_memory(
                        # target_project_id, source_project_id)` is a SEPARATE method that
                        # internally requires an active grant row to return anything (FR-005's
                        # structural enforcement, research.md Decision 1)

apps/api/tests/agents/    # ADDS: test_memory.py, test_memory_isolation.py, test_grants.py,
                          # test_retention.py

apps/api/migrations/versions/
└── <rev>_agents_memory_tables.py

apps/web/src/features/agents/    # EXTENDS 012's feature directory
├── MemoryGrantPanel.tsx
├── RetentionPolicyForm.tsx
└── i18n/messages.ts (extended)
```

**Structure Decision**: Extends the existing `agents` module and frontend feature directory from
012, rather than creating new ones (human-confirmed). The repository layer's two distinct query
methods (`get_project_memory` vs. `get_granted_cross_project_memory`) is the structural enforcement
mechanism for FR-005 — there is no single flexible query method that could be misused to bypass
grant checking.

## Testing Strategy

Per Constitution IV/XI/XII and FR-004/FR-005/FR-008/FR-011/FR-013, tests are required. Minimum
scenarios beyond standard positive-path CRUD:

1. **Default isolation**: memory retrieval scoped to Project A never returns Project B's records
   without a grant, multi-Project fixtures (FR-004, FR-005, SC-001).
2. **Structural cross-project denial**: confirm no repository method exists that accepts an
   unchecked arbitrary cross-project read (a code-structure assertion, mirroring 012's
   reflection-based write-boundary test pattern applied here to cross-project reads).
3. **Grant creates access, logged**: an active grant allows Project B to read Project A's memory,
   and each such read produces a log entry identifying the grant (FR-006, FR-007, SC-003).
4. **Grant revocation is immediate**: no cross-project read succeeds after revocation, no grace
   period (FR-008, SC-004).
5. **Grant creation requires dual-scope authority**: only an administrator with governing access to
   both Projects may create/revoke a grant (FR-009).
6. **Cross-project write rejection**: a run cannot write memory to a Project other than its own
   (FR-013, Edge Cases).
7. **Retention expiry enforcement**: a record past its Project's retention window is unretrievable
   through both same-Project and grant-mediated paths (FR-011, SC-005).
8. **Explicit deletion enforcement**: a deleted record is immediately unretrievable everywhere,
   deletion is auditable (FR-012, SC-005).
9. **Provenance completeness**: every retrieved record carries its provenance fields, never omitted
   (FR-002, SC-002).
10. **Tenant isolation**: non-enumerating denial for unauthorized memory/grant access (FR-014).

## Complexity Tracking

*No violations — table omitted.*
