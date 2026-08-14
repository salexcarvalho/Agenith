# Data Model: Approval Engine

## ApprovalPolicy

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| scope_type | enum(`project`,`workspace`,`organization`) | Permitted-scope pattern (Assumptions) |
| scope_id | UUID | References the Project/Workspace/Organization by id |
| risk_class | enum(`READ`,`GENERATE`,`INTERNAL_WRITE`,`EXTERNAL_WRITE`,`DESTRUCTIVE`,`SECURITY_SENSITIVE`) | |
| autonomy_level | enum(`READ_ONLY`,`AUTO`,`SUPERVISED`,`HUMAN_REQUIRED`) | Write-time validated against FR-003's floor for DESTRUCTIVE/SECURITY_SENSITIVE |
| set_by | UUID (FK → User) | |
| updated_at | timestamptz | |

Unique constraint: `(scope_type, scope_id, risk_class)`.

Write-time check constraint (application-layer, mirroring 003/004's precedent of enforcing
cross-entity invariants outside the DB): `risk_class IN (DESTRUCTIVE, SECURITY_SENSITIVE) →
autonomy_level = HUMAN_REQUIRED` (FR-003).

## ApprovalRequest

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| project_id | UUID (FK → Project) | |
| risk_class | enum (as above) | |
| action_context | jsonb | Opaque payload from the calling feature (e.g., 012's run/step id, once populated) — this feature does not interpret its contents beyond display |
| initiating_actor_id | UUID (FK → User) | Used for FR-008's self-approval check |
| status | enum(`pending`,`approved`,`rejected`,`cancelled`) | |
| created_at | timestamptz | |
| resolved_at | timestamptz, nullable | |

## ApprovalDecision

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| request_id | UUID (FK → ApprovalRequest) | |
| approver_id | UUID (FK → User) | MUST differ from `ApprovalRequest.initiating_actor_id` (FR-008) |
| decision | enum(`approve`,`reject`) | |
| rationale | text, not null, non-empty | FR-010 |
| created_at | timestamptz | |

Unique constraint: none required across `(request_id, approver_id)` in this feature's schema (a
future N-approval feature might add one to prevent double-voting, but that's that feature's
decision — research.md Decision 3 only requires the table shape support multiple rows, not that
this feature enforce uniqueness it doesn't need yet).

## Relationships Summary

```text
Project (003) 1───* ApprovalPolicy (scope_type=project)
Workspace/Organization (003) 1───* ApprovalPolicy (scope_type=workspace/organization)
Project 1───* ApprovalRequest
ApprovalRequest 1───0..* ApprovalDecision (research.md Decision 3 — N-approval-ready)
User (001) 1───* ApprovalRequest (as initiating_actor_id)
User 1───* ApprovalDecision (as approver_id)
```

## Note on 012 decoupling

Neither `ApprovalRequest` nor any other table here holds a hard foreign key to 012's `AgentRun`/
`Step` — `action_context` is an opaque JSON payload the calling feature populates and this feature
never joins against. This preserves research.md Decision 2's module independence: 013 can be built,
migrated, and tested with zero schema coupling to `agents`.
