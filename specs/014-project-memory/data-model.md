# Data Model: Project Memory

## MemoryRecord

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| project_id | UUID (FK → Project) | |
| content | text/jsonb | |
| source_run_id | UUID, nullable | Denormalized reference to 012's `AgentRun`, not a hard FK (mirrors 011's `AiUsageRecord` decoupling precedent — memory must remain readable independent of run-record lifecycle) |
| source_agent_id | string, nullable | Catalog reference (012's `Agent.id`, code-defined, not a table) |
| created_at | timestamptz | Provenance timestamp (FR-001) |
| deleted_at | timestamptz, nullable | Explicit deletion (FR-012) — soft-delete; retrieval always filters `deleted_at IS NULL` |

Retention expiry (FR-011) is evaluated at read time against `MemoryRetentionPolicy.window_days`,
not a stored `expires_at` column — avoids needing to rewrite every record when a policy changes
(consistent with 011's non-retroactive-pricing-change precedent: a policy change affects future
evaluation, not stored state).

## MemoryAccessGrant

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| source_project_id | UUID (FK → Project) | The Project whose memory is being read |
| target_project_id | UUID (FK → Project) | The Project granted read access |
| granted_by | UUID (FK → User) | Administrator with governing access to both (FR-006) |
| reason | text | Rationale for the grant |
| created_at | timestamptz | |
| revoked_at | timestamptz, nullable | Null = active (research.md Decision 2, presence/absence-as-state) |
| revoked_by | UUID, nullable (FK → User) | |

Unique constraint on `(source_project_id, target_project_id)` WHERE `revoked_at IS NULL` (partial
unique index) — prevents duplicate active grants for the same pair while allowing historical
revoked rows to remain for audit purposes.

## MemoryAccessLog

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| grant_id | UUID (FK → MemoryAccessGrant) | |
| accessed_by_run_id | UUID, nullable | Which run performed the cross-project read (FR-007) |
| accessed_at | timestamptz | |

## MemoryRetentionPolicy

| Field | Type | Notes |
|---|---|---|
| project_id | UUID (FK → Project, PK) | One policy per Project |
| window_days | integer, nullable | Null = no expiry (retain indefinitely, the default) |
| set_by | UUID (FK → User) | |
| updated_at | timestamptz | |

## Relationships Summary

```text
Project (003) 1───* MemoryRecord
Project 1───* MemoryAccessGrant (as source_project_id)
Project 1───* MemoryAccessGrant (as target_project_id)
Project 1───1 MemoryRetentionPolicy
MemoryAccessGrant 1───* MemoryAccessLog
AgentRun (012, denormalized reference) ─── MemoryRecord.source_run_id (not FK)
```

## Note on structural isolation (research.md Decision 1)

The repository layer exposes exactly two read methods:
`get_project_memory(project_id)` — same-Project only, no other-Project parameter exists.
`get_granted_cross_project_memory(target_project_id, source_project_id)` — internally joins against
`MemoryAccessGrant` and returns empty if no active grant row exists; there is no variant of this
method that skips the grant check. FR-005's structural guarantee rests on these two methods being
the only entry points — verified by the code-structure test in plan.md's Testing Strategy item 2.
