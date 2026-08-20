# Data Model — AI Board Analysis (029)

## New tables

### brainstorm_analyses

One row per triggered analysis. At most one row per project may be applicable or
in-flight (partial unique index).

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| project_id | UUID FK projects | indexed |
| canvas_id | UUID FK brainstorm_canvases | |
| run_id | UUID FK agent_runs | the producing run (012) |
| status | text | `running` → `proposed` → `applied` / `dismissed` / `superseded`; `failed` from `running` |
| triggered_by | UUID FK users | |
| applied_by | UUID FK users, nullable | set on first accepted apply |
| approval_request_id | UUID nullable | 013 request when policy blocked the apply |
| created_at / updated_at | timestamptz | |

**Constraint**: `UNIQUE (project_id) WHERE status IN ('running','proposed')` — enforces
FR-019 (one applicable proposal) and FR-020 (busy rejection) at the schema level.

### brainstorm_analysis_groups

Proposed triage groups, ordered; name editable until the group is materialized.

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| analysis_id | UUID FK brainstorm_analyses | cascade delete |
| name | text | default names seeded: Viable / Needs analysis / Not viable |
| position | text | fractional rank, same helper as lanes |
| lane_id | UUID FK brainstorm_lanes, nullable | set when materialized (created or reused) |

### brainstorm_analysis_entries

One card's classification within an analysis.

| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| analysis_id | UUID FK brainstorm_analyses | cascade delete |
| group_id | UUID FK brainstorm_analysis_groups | |
| card_id | UUID FK brainstorm_cards | ON DELETE no action — apply marks `skipped` when gone |
| justification | text | non-empty (FR-004) |
| resolution | text | `pending` → `accepted` / `rejected` / `skipped` |
| resolved_at | timestamptz nullable | |

**Constraint**: `UNIQUE (analysis_id, card_id)` — one classification per card per
analysis (FR-004: exactly one group).

## Touched existing models

- **agent_runs / artifacts (012)**: unchanged; the analysis stores the raw model output
  as a regular run artifact, and `brainstorm_analyses.run_id` links to it.
- **brainstorm_lanes (028)**: unchanged; lanes referenced by `groups.lane_id` on
  materialization.
- **idea activity (006)**: new event type `idea_classified` carrying justification +
  run id, written on apply for entries whose card links an Idea.

## State transitions

```
running ──complete──▶ proposed ──apply(all/partial)──▶ applied
   │                     │  ▲                          (terminal)
   │                     │  └─ rename groups (no transition)
   │                     ├──dismiss──▶ dismissed (terminal)
   │                     └──new analysis completes──▶ superseded (terminal)
   └──provider/validation failure──▶ failed (terminal)
```

- `proposed → applied` requires 013's check to return allowed, or an approved request.
- A `blocked_pending_approval` apply keeps status `proposed` and stores
  `approval_request_id`; the approved decision re-drives the same apply.
- Entries resolve independently (`accepted`/`rejected`); `applied` means every entry is
  resolved and at least one was accepted; dismissing resolves all pending as rejected.
