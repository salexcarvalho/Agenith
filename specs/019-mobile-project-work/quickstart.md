# Quickstart: Mobile Project Work

## Prerequisites

- 018's mobile foundation available. A test account with edit permission in a Project containing
  Ideas, a Board with Tasks, and at least one pending `ApprovalRequest` naming them as approver.

## Validation Scenario 1 — Ideas (User Story 1)

1. View the Ideas list — expect it matches the same account's Web view.
2. Open an Idea, add a comment — expect it appears in the thread.
3. Create a new Idea — expect it appears in the list.
4. As a member without edit permission, attempt to edit an Idea — expect the same denial Web would
   show.

## Validation Scenario 2 — Tasks and Board movement (User Story 2)

1. View a Board's Tasks — expect they match Web's view.
2. Open a Task, edit its content — expect the change persists.
3. Move the Task to a different column via the mobile action sheet — expect the same server-side
   move result as Web's drag-and-drop would produce.
4. Attempt a move that would exceed a column's WIP limit — expect a clear rejection, not a silent
   allow.

## Validation Scenario 3 — Approvals (User Story 3)

1. View the approval inbox — expect the pending request listed.
2. Approve it with a rationale — expect the same audit entry 013's Web-submitted decision would
   produce.
3. Attempt to decide a request where the account is the initiating actor — expect the same
   self-approval rejection 013 enforces server-side.

## Validation Scenario 4 — Activity and AI assistance (User Story 4)

1. View the Project activity summary — expect it reflects recent Idea/Task/approval events.
2. On the Idea editor, request AI writing assistance — expect a suggestion requiring explicit
   acceptance.
3. Decline the suggestion — expect the Idea content unchanged.
4. Simulate a gateway failure during assistance — expect manual editing still works.

## Expected Outcome

All scenarios pass with zero new backend endpoints exercised, identical RBAC/audit/approval
behavior to Web, and zero AI-suggested content applied without explicit acceptance.
