# Data Model: Brainstorm Web

## BrainstormCanvas

One per Project (research.md Decision 3).

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| project_id | UUID (FK → Project) | Unique — enforces 1:1 with Project |
| created_at | timestamptz | |
| updated_at | timestamptz | Bumped on any card/edge mutation, supports SC-001 verification |

## BrainstormCard

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| canvas_id | UUID (FK → BrainstormCanvas) | |
| idea_id | UUID (FK → Idea, 006) | MUST belong to the same Project as canvas_id's Project (FR-003) — enforced at the application layer, mirroring 007's Task-Idea link check (research.md Decision 2 of 007) |
| position_x | numeric | |
| position_y | numeric | |
| created_by | UUID (FK → User) | |
| created_at | timestamptz | |
| updated_at | timestamptz | Used for per-card last-write-wins resolution (FR-009) |
| ai_validation_ref | UUID, nullable (FK → future AiValidationRequest table) | Structural extensibility hook only (FR-014) — always NULL in this feature, no writer populates it, mirroring 006's `IdeaValidationArtifact` and 007's `TaskAttachmentRef`/`TaskGithubRef`/`TaskSpecRef` pattern |

Comments and approval/decision history are NOT stored on `BrainstormCard` — they are read via
`idea_id` from 006's existing `IdeaComment` and `IdeaTransition` tables (research.md Decision 2).

## BrainstormEdge

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| canvas_id | UUID (FK → BrainstormCanvas) | |
| from_card_id | UUID (FK → BrainstormCard) | MUST belong to the same canvas_id as to_card_id (FR-007) |
| to_card_id | UUID (FK → BrainstormCard) | |
| created_by | UUID (FK → User) | |
| created_at | timestamptz | |

Constraint: `from_card_id != to_card_id` (no self-edge — not explicitly required by spec but a
reasonable data-integrity default, documented here as an Assumption-level detail, not a new product
decision).

## State / Lifecycle

No entity in this feature has a lifecycle state machine of its own (unlike 006's Idea or 007's
Task) — cards and edges are simple present/removed, with removal being a hard delete (not
soft-delete/archival), since removing a card/edge from a canvas is explicitly a reversible spatial
arrangement action, not a governed lifecycle transition (Edge Cases: "removing a card is a
canvas-only action, never a cascading Idea deletion" — the Idea itself retains 006's full lifecycle
and audit trail regardless of card presence).

## Relationships Summary

```text
Project (003) 1───1 BrainstormCanvas
BrainstormCanvas 1───* BrainstormCard
BrainstormCanvas 1───* BrainstormEdge
BrainstormCard *───1 Idea (006, same-Project constraint)
BrainstormEdge *───1 BrainstormCard (from_card_id)
BrainstormEdge *───1 BrainstormCard (to_card_id)
```
