# Data Model — Spec Task Generation (031)

## New tables

### task_plans
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| project_id | UUID FK projects | indexed |
| specification_id | UUID FK idea_specifications | the generating version (immutable) |
| run_id | UUID FK agent_runs | |
| status | text | `generating` → `proposed` → `applied` / `superseded` / `dismissed`; `failed` |
| generated_by / applied_by | UUID FK users (applied_by nullable) | |
| board_id / column_id | UUID nullable | chosen at apply time, recorded for history |
| approval_request_id | UUID nullable | |
| created_at / updated_at | timestamptz | |

**Constraint**: `UNIQUE (specification_id) WHERE status IN ('generating','proposed')`.

### task_plan_entries
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| plan_id | UUID FK task_plans (cascade) | |
| position | int | stable ordering from the model output |
| title / description | text | editable while proposed |
| priority | text nullable | LOW / MEDIUM / HIGH |
| removed | bool default false | review-time removal |
| created_task_id | UUID FK tasks, nullable | set on apply |

## Touched existing tables
- **task_spec_refs (007)**: + nullable `specification_id` FK `idea_specifications` —
  additive migration; existing rows (none) unaffected.

## State transitions
```
generating ──validated──▶ proposed ──apply (013 ok, atomic)──▶ applied (terminal)
    │                       │  ▲
    │                       │  └─ entry edits / removals
    │                       ├──dismiss──▶ dismissed (terminal)
    │                       └──new generation──▶ superseded (terminal)
    └──failure──▶ failed (terminal)
```
