# Data Model: Ideas

## Idea

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `project_id` | UUID, FK → Project, not null | Immutable after creation |
| `title` | varchar, not null | FR-001, validated non-empty/max-length (US1 scenario 3) |
| `description` | text, nullable | |
| `tags` | text[] or jsonb array, nullable | Free-text, no controlled vocabulary (Assumptions) |
| `state` | enum(`DRAFT`, `PROPOSED`, `IN_REVIEW`, `APPROVED`, `PLANNED`, `IN_EXECUTION`, `DONE`, `REJECTED`, `ARCHIVED`), not null, default `DRAFT` | PRD §10, FR-004 |
| `created_by` | UUID, FK → User, not null | |
| `created_at` | timestamptz, not null | |
| `updated_at` | timestamptz, not null | |

**Lifecycle graph** (FR-004, FR-005, FR-006):

```text
DRAFT → PROPOSED → IN_REVIEW → APPROVED → PLANNED → IN_EXECUTION → DONE   (terminal)
                        ↓
                    REJECTED    (terminal, reachable from IN_REVIEW and APPROVED per FR-004's
                                 explicit transition graph — a review decision, or a later
                                 reversal before planning/execution starts)
Any non-terminal state → ARCHIVED   (terminal, reachable from any non-terminal state, FR-006)
```

`DONE`, `REJECTED`, `ARCHIVED` are terminal — no outgoing transitions (FR-005).

## IdeaTransition (append-only)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `idea_id` | UUID, FK → Idea, not null | |
| `from_state` | enum (same as `Idea.state`), not null | |
| `to_state` | enum (same as `Idea.state`), not null | |
| `actor_user_id` | UUID, FK → User, not null | FR-007 — never null, no system-initiated transitions possible |
| `rationale` | text, nullable | FR-007, optional |
| `created_at` | timestamptz, not null | |

**Immutability**: rows are never updated or deleted after insert — this table IS the audit trail
for lifecycle decisions (research.md Decision 3), not a separate concern.

**Concurrency rule** (FR-012): the transition-creating operation MUST use the current `Idea.state`
in its WHERE clause (optimistic concurrency: `UPDATE ... WHERE state = :expected_from_state`) so a
losing concurrent request affects zero rows and is detected/rejected rather than silently
overwriting the winner's transition.

## IdeaComment

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `idea_id` | UUID, FK → Idea, not null | |
| `author_user_id` | UUID, FK → User, not null | |
| `body` | text, not null | |
| `created_at` | timestamptz, not null | |
| `edited_at` | timestamptz, nullable | Set on edit (FR-011) |
| `deleted_at` | timestamptz, nullable | Soft-delete — set on delete, body retained or cleared per
  plan-level choice (spec.md Assumptions defers the exact retention mechanism); `deleted_at IS NOT
  NULL` is what activity-history rendering uses to show "comment deleted" rather than omitting the
  entry entirely (FR-011) |

**Flat structure** (Clarifications): no `parent_comment_id` — no threading in this feature's scope.

## IdeaValidationArtifact (new, inert — FR-015, research.md Decision 4)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `idea_id` | UUID, FK → Idea, not null | |
| `created_at` | timestamptz, not null | |
| *(no other columns yet)* | | Deliberately minimal — later AI-validation feature (010+) adds its
  own columns/related tables referencing this one; this feature creates zero rows in it |

## Activity History (not a table — derived view)

`GET /ideas/{id}/activity` merges `IdeaTransition` and `IdeaComment` rows for the given `idea_id`,
sorted by `created_at` ascending, into one timeline (FR-010). The Idea's own `created_at` is
represented as the timeline's first synthetic entry (a "created" event), not a literal Idea row
included in the merge.

## Validation rules (from Functional Requirements)

- `Idea.title`: non-empty, within a reasonable max length (FR-001, US1 acceptance scenario 3).
- `Idea.state` transitions: only as defined in the lifecycle graph above; any other transition
  attempt is rejected (FR-004).
- Terminal-state Ideas (`DONE`/`REJECTED`/`ARCHIVED`) reject further `IdeaTransition` creation
  (FR-005) but continue to accept `IdeaComment` creation (Edge Cases).
- Every `IdeaTransition.actor_user_id` MUST correspond to an authorized Project member at the time
  of the transition — enforced by the `ideas`-extended capability check (research.md Decision 2),
  not by the table schema alone.
- Existence-check responses for any Idea/comment the requester lacks Project access to MUST be
  404, never a distinguishable 403 (FR-017, matching 003/004's non-enumeration discipline).
