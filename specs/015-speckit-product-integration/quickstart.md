# Quickstart: SpecKit Product Integration

## Prerequisites

- 006/007/012/013's design artifacts available. A Project with at least one APPROVED-state Idea and
  a Task, and an eligible approver (013's PROJECT_MANAGER/`approver` resolution).

## Validation Scenario 1 — Context assembly with approved-only content (User Story 1)

1. `POST /api/projects/{project_id}/speckit/contexts` including one APPROVED Idea and one DRAFT
   Idea's id — expect 400 `content_not_approved` for the DRAFT one (or, if the endpoint silently
   filters per FR-002's "exclude" wording, expect 201 with only the APPROVED Idea present — the
   exact reject-vs-filter behavior is a plan-level choice, either satisfies FR-002).
2. Resubmit with only the APPROVED Idea/Task — expect 201.
3. Modify the source Idea's content, re-fetch the context (`GET .../contexts/{id}`) — expect
   unchanged content (FR-003).

## Validation Scenario 2 — Draft assistance (User Story 2)

1. `POST .../contexts/{context_id}/draft-assistance` with an instruction — expect 201, `status:
   pending`.
2. `POST .../draft-suggestions/{id}/decide` with `{ "decision": "decline" }` — expect the context
   unchanged.
3. Repeat with `{ "decision": "accept" }` on a new suggestion — expect the context's content now
   includes it.

## Validation Scenario 3 — Export approval gate (User Story 3)

1. `POST .../contexts/{context_id}/export` — expect 202, `status: pending_approval`,
   `approval_request_id` populated (013's HUMAN_REQUIRED default for INTERNAL_WRITE).
2. As the eligible approver, decide the request via 013's existing `POST
   /api/projects/{project_id}/approvals/requests/{request_id}/decisions` with `{ "decision":
   "approve", "rationale": "ready" }`.
3. `GET .../exports` — expect the finalized export now listed, referencing the
   `approval_request_id` from step 1.
4. Repeat steps 1-2 with `{ "decision": "reject" }` on a new context — expect no export produced,
   `GET .../exports` count unchanged.

## Validation Scenario 4 — Version history immutability (User Story 4)

1. Produce two finalized exports (Scenario 3) at different times.
2. `GET .../exports/{export_id}` for each — expect distinct `version_label`/content, each
   byte-identical across repeated calls.

## Expected Outcome

All scenarios pass with zero exports produced without a resolved approval, zero agent suggestions
silently applied, and zero calls to any Claude Code execution or `/speckit.tasks` mechanism
anywhere in this feature's code.
