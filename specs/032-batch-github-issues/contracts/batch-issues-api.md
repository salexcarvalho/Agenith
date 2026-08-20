# API Contract — Batch GitHub Issues (032)

## POST /projects/{project_id}/github/issue-batches
Capability: same as 016's issue creation. Body: `{"task_ids": [UUID, ...]}` (1..30).
- 200 → `BatchResult { outcomes: [{task_id, status: "created"|"failed", issue_url?, error?}] }`
- 202 `{approval_request_id}` — nothing sent to GitHub (013 EXTERNAL_WRITE)
- 400 `empty_selection` / `batch_too_large` / `task_already_linked` (validation, whole batch)
- 404 non-enumeration (unknown/foreign task)
- 409 `no_repository_linked` (016's outcome)

Re-driving after approval: POST the same route again (poll-on-read; the approved
request in action_context authorizes it).

## GET /tasks/{task_id} (existing, extended)
Response gains `branch_suggestion: string` (derived).

## Web
Board detail gains "Create GitHub issues" batch action over unlinked selected tasks;
task detail shows the branch suggestion with copy. Strings pt-BR + en-US.
