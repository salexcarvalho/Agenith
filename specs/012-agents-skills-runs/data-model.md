# Data Model: Agents, Skills & Runs

## Agent / Skill (code-defined, not a table — research.md Decision 1)

```python
# Illustrative shape, not a schema — lives in catalog.py
Agent(
    id: str,               # e.g., "idea-analyst"
    name: str,              # display name, e.g., "Idea Analyst"
    version: str,           # semantic version, bumped on catalog change
    skills: list[Skill],
)
Skill(
    id: str,
    name: str,
    risk_class: Literal["READ", "GENERATE"],  # never anything higher in this feature (FR-014)
)
```

## AgentEnablement

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| project_id | UUID (FK → Project) | |
| agent_id | string | References `catalog.py`'s fixed `Agent.id`, not a DB foreign key (the catalog isn't a table) |
| enabled | boolean | |
| enabled_by | UUID (FK → User) | |
| updated_at | timestamptz | |

Unique constraint: `(project_id, agent_id)`.

## AgentRun

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| project_id | UUID (FK → Project) | |
| requested_by | UUID (FK → User) | |
| agent_id | string | Catalog reference (as above) |
| skill_id | string, nullable | If the run targets a specific skill |
| model_provider | string, nullable | Denormalized from 011's gateway call, mirrors 011's own denormalization pattern |
| model_id | string, nullable | |
| request_content | text | What was requested (FR-006) |
| status | enum(`in_progress`,`completed`,`failed`,`partial`) | |
| final_outcome_summary | text, nullable | Populated on completion/failure |
| created_at | timestamptz | |
| completed_at | timestamptz, nullable | |

## Step

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| run_id | UUID (FK → AgentRun) | |
| sequence | integer | Ordering within the run |
| kind | enum(`agent_action`,`delegation`,`gateway_call`) | `delegation` covers Story 3's visible-not-hidden requirement |
| description | text | Human-readable summary of what happened |
| status | enum(`in_progress`,`completed`,`failed`) | |
| usage_record_id | UUID, nullable (FK → AiUsageRecord, 011) | Links to 011's usage ledger via its existing `run_id`-adjacent hook (FR-009) — populated when `kind = gateway_call` |
| created_at | timestamptz | |

## Artifact

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| step_id | UUID (FK → Step) | |
| kind | string | e.g., `text_suggestion`, `document_draft` — content classification only, no "apply" semantics (FR-015) |
| content | text/jsonb | The advisory output itself |
| created_at | timestamptz | |

## Relationships Summary

```text
Project (003) 1───* AgentEnablement
Project 1───* AgentRun
AgentRun 1───* Step
Step 1───0..* Artifact
Step 0..1───1 AiUsageRecord (011, via usage_record_id)
Agent/Skill (code, catalog.py) ─── referenced by string id from AgentEnablement/AgentRun/Step,
  never a hard FK (the catalog is not a table)
```

## Note on write-capability absence (FR-014)

No table in this data model is ever written to by anything outside the `agents` module's own
application layer, and no application-layer function in this module writes to any table belonging
to another module (`ideas`, `boards`, `tasks`, etc.). This is the structural enforcement mechanism
for FR-014 — verified by the test in plan.md's Testing Strategy item 1 (reflection over the
module's functions), not merely asserted here.
