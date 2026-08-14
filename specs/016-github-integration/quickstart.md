# Quickstart: GitHub Integration

## Prerequisites

- 007/013's design artifacts available. An Organization OWNER, a Project with an authorized
  member, an eligible 013 approver.

## Validation Scenario 1 — Connection and repository linking (User Story 1)

1. As the Organization OWNER, `POST .../integrations/github/connection` with a token — expect 201,
   masked response only.
2. `POST /api/projects/{project_id}/integrations/github/repositories` with `{
   "repository_owner": "acme", "repository_name": "widgets" }` — expect 201.
3. Attempt drafting (Scenario 2) against a Task in a Project with no linked repository — expect 400
   `no_repository_linked`.
4. As a non-OWNER, repeat step 1 — expect 403.

## Validation Scenario 2 — Draft assistance (User Story 2)

1. `POST /api/tasks/{task_id}/integrations/github/draft` with an instruction — expect 201,
   `status: draft`, editable title/body.
2. Simulate a gateway (011) failure during drafting — expect the member can still submit `{
   "title", "body" }` manually and proceed.

## Validation Scenario 3 — Approval-gated creation (User Story 3)

1. `POST /api/tasks/{task_id}/integrations/github/issue` — expect 202, `status:
   pending_approval`, `approval_request_id` populated (013's EXTERNAL_WRITE default).
2. As the eligible approver, approve via 013's existing decision endpoint.
3. `GET /api/tasks/{task_id}/integrations/github/issue` — expect `status: created`,
   `external_id`/`external_url` populated.
4. Repeat step 1 against the SAME Task — expect 400 `duplicate_issue_link` (FR-012).
5. On a new Task, repeat steps 1-2 but mock the GitHub API call to fail — expect 502
   `github_call_failed`, and confirm `GET .../issue` returns 404 (no partial row written, FR-011).
6. Repeat step 1, then reject via 013 — expect no GitHub call made, draft remains available.

## Expected Outcome

All scenarios pass with zero issues created without a resolved 013 policy outcome, zero raw
credential exposure, zero duplicate issues, and zero partial `TaskGithubRef` rows after a failure.
