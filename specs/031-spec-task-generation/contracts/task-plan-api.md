# API Contract — Spec Task Generation (031)

Tasks module; capability `TASK_CREATE` for mutation, membership for reads, 404
non-enumeration.

## POST /projects/{project_id}/ideas/{idea_id}/task-plans
Generate from the idea's current Specification.
- 201 → `TaskPlanResponse` (status `proposed`)
- 409 `no_current_specification` · 409 `plan_generation_running`
- 422 `no_model_configured` · 502 `provider_call_failed` / `invalid_model_output`

## GET /projects/{project_id}/ideas/{idea_id}/task-plans
All plans for the idea's specifications, newest first.

## GET /projects/{project_id}/task-plans/{plan_id}
One plan with entries.

## PATCH /projects/{project_id}/task-plans/{plan_id}/entries/{entry_id}
Body: any of `{"title","description","priority","removed"}` — proposed-only; 409
`plan_not_proposed` otherwise.

## POST /projects/{project_id}/task-plans/{plan_id}/apply
Body: `{"board_id": UUID, "column_id": UUID}`.
- 200 → `ApplyPlanResponse { created_task_ids: [UUID], plan: TaskPlanResponse }`
- 202 `{approval_request_id}` — nothing created (013)
- 409 `plan_not_proposed` · 422 `invalid_target` (board/column missing or mismatched)
- Atomic: failure creates nothing.

## POST /projects/{project_id}/task-plans/{plan_id}/dismiss
Proposed-only → `dismissed`.

## TaskPlanResponse
```json
{ "id": "…", "specification_id": "…", "run_id": "…", "status": "proposed",
  "generated_by": "…", "applied_by": null, "board_id": null, "column_id": null,
  "approval_request_id": null, "created_at": "…",
  "entries": [ { "id": "…", "position": 1, "title": "…", "description": "…",
                  "priority": "MEDIUM", "removed": false, "created_task_id": null } ] }
```

## Web
The Specification panel (030) gains a "Generate tasks" action when the spec is current;
plan review UI: editable entries, remove toggle, board/column picker, apply/dismiss,
approval-pending state. Strings pt-BR + en-US.
