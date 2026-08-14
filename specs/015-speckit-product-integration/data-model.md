# Data Model: SpecKit Product Integration

## SpecKitContext

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| project_id | UUID (FK → Project) | |
| assembled_by | UUID (FK → User) | |
| content_snapshot | jsonb | Denormalized copy of selected approved Idea/Task content (research.md Decision 2), never a live join |
| created_at | timestamptz | |

## SpecKitDraftSuggestion

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| context_id | UUID (FK → SpecKitContext) | |
| run_id | UUID, nullable | Denormalized reference to 012's `AgentRun` (011/014 precedent, not a hard FK) |
| suggested_content | text | |
| status | enum(`pending`,`accepted`,`declined`) | |
| decided_by | UUID, nullable (FK → User) | |
| created_at | timestamptz | |
| decided_at | timestamptz, nullable | |

## SpecKitExport

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| project_id | UUID (FK → Project) | |
| context_id | UUID (FK → SpecKitContext) | The exact snapshot this export was produced from (FR-009) |
| approval_request_id | UUID | Denormalized reference to 013's `ApprovalRequest` (FR-011) — not a hard FK, following the same cross-module decoupling precedent as 011/014 |
| export_content | jsonb/text | Immutable, denormalized final artifact content (FR-013) |
| version_label | string | e.g., sequential per-Project counter or timestamp-derived, for FR-012's history ordering |
| created_at | timestamptz | |

## Relationships Summary

```text
Project (003) 1───* SpecKitContext
SpecKitContext 1───* SpecKitDraftSuggestion
SpecKitContext 1───0..* SpecKitExport (a context could theoretically be exported more than once,
  e.g., re-approved after a rejection-and-resubmission cycle produced a NEW context — each export
  still references its own exact context)
Project 1───* SpecKitExport
AgentRun (012, denormalized) ─── SpecKitDraftSuggestion.run_id
ApprovalRequest (013, denormalized) ─── SpecKitExport.approval_request_id
```

## Note on immutability guarantee

Both `SpecKitContext.content_snapshot` and `SpecKitExport.export_content` are write-once fields —
no application-layer function updates them after creation (mirroring 011's `AiUsageRecord` and
014's approach to provenance immutability). This is the structural mechanism behind FR-003/FR-013,
verified by the code-structure test in plan.md's Testing Strategy (no update path exists for either
field).
