# API Contract — Idea Specification (030)

Mounted in the ideas module; same capability discipline as 006 (edit for mutation,
view/membership for reads, 404 non-enumeration).

## POST /projects/{project_id}/ideas/{idea_id}/specifications
Draft from AI (Project Planner). Rejections: 409 `idea_not_approved` (state-specific
message), 409 `draft_generation_running`, 422 `no_model_configured`, 502
`provider_call_failed` / `invalid_model_output`.
201 → `SpecificationResponse` (status `draft`, next version number).

## GET /projects/{project_id}/ideas/{idea_id}/specifications
All versions, newest first. 200 → `[SpecificationResponse]`.

## GET /projects/{project_id}/ideas/{idea_id}/specifications/current
404 `not_found` when none is current.

## PATCH /projects/{project_id}/ideas/{idea_id}/specifications/{spec_id}/sections/{section_key}
Body `{"content": "<markdown, non-empty>"}` — draft-only; 409 `specification_immutable`
otherwise; 422 on unknown section key. 200 → updated `SpecificationResponse`.

## POST /projects/{project_id}/ideas/{idea_id}/specifications/{spec_id}/approve
013 INTERNAL_WRITE check first. 200 → `SpecificationResponse` (status `current`, idea
now PLANNED) · 202 `{approval_request_id}` (nothing changed) · 409
`specification_not_draft` / `idea_not_approved`.

## POST /projects/{project_id}/ideas/{idea_id}/specifications/{spec_id}/discard
Draft-only. 200 → status `discarded`.

## SpecificationResponse
```json
{ "id": "…", "idea_id": "…", "version": 2, "status": "draft",
  "sections": {"objective": "…", "...": "…"},
  "source_run_id": "…", "approval_request_id": null,
  "created_by": "…", "approved_by": null,
  "created_at": "…", "updated_at": "…", "approved_at": null }
```

## Web
Idea detail gains a Specification tab: request draft, section editor (draft only),
version history, approve/discard with the standard approval-pending state. Strings in
pt-BR + en-US.
