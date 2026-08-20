# Data Model — Idea Specification (030)

## New table: idea_specifications

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| idea_id | UUID FK ideas | indexed |
| version | int | 1..n per idea; `UNIQUE (idea_id, version)` |
| status | text | `generating` → `draft` → `current` / `superseded`; `failed`, `discarded` |
| sections | JSONB | map of the 9 fixed keys → markdown (non-empty on draft+) |
| source_run_id | UUID FK agent_runs, nullable | null for cloned drafts |
| approval_request_id | UUID nullable | 013 request when approval blocked |
| created_by / approved_by | UUID FK users (approved_by nullable) | |
| created_at / updated_at / approved_at | timestamptz (approved_at nullable) | |

**Constraints**
- `UNIQUE (idea_id, version)`
- `UNIQUE (idea_id) WHERE status = 'generating'` — one in-flight draft (busy)
- `UNIQUE (idea_id) WHERE status = 'current'` — one current specification

Section keys (fixed): `objective`, `scope`, `functional_requirements`,
`non_functional_requirements`, `acceptance_criteria`, `architecture_notes`,
`dependencies`, `risks`, `implementation_outline`.

## State transitions

```
generating ──validated──▶ draft ──approve (013 ok)──▶ current ──newer approved──▶ superseded
    │                      │  ▲                         (immutable)               (immutable)
    │                      │  └─ section edits (no transition)
    │                      └──discard──▶ discarded (terminal)
    └──model/validation failure──▶ failed (terminal)
```

Approval side effects (single transaction): supersede previous current; Idea
APPROVED → PLANNED via 006's transition (actor = approver).
