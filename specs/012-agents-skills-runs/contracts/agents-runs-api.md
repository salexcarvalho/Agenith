# API Contract: Agents, Skills & Runs

All endpoints require an authenticated session plus Project-membership authorization (004's
capability matrix, extended). Non-enumerating 404 applies throughout (FR-011).

## GET /api/agents/catalog

Lists the fixed built-in catalog (no Project scoping needed — the catalog itself is global/code-
defined, per data-model.md).

**200** `[{ "id", "name", "version", "skills": [{ "id", "name", "risk_class" }] }]`

## GET /api/projects/{project_id}/agents/enablements

**200** `[{ "agent_id", "enabled", "enabled_by", "updated_at" }]`

**404** No Project access.

## PATCH /api/projects/{project_id}/agents/enablements/{agent_id}

Body: `{ "enabled": true|false }`.

**200** Updated enablement.

**400** `unknown_agent` — `agent_id` not in the fixed catalog (FR-002).

**403** Requester lacks the permitted scope (004's capability check).

**404** No Project access.

## POST /api/projects/{project_id}/agents/runs

Starts a run. Body: `{ "agent_id", "skill_id", "request_content" }`.

**201** `{ "id", "status": "in_progress", "agent_id", "skill_id", "requested_by", "created_at" }`.

**400** `agent_not_enabled` — agent not enabled for this Project (FR-004).

**404** No Project access.

## GET /api/projects/{project_id}/agents/runs/{run_id}

Full timeline: run + ordered steps + artifacts + usage links.

**200** `{ "id", "status", "agent_id", "skill_id", "model_provider", "model_id",
"request_content", "final_outcome_summary", "steps": [{ "id", "sequence", "kind", "description",
"status", "usage_record_id" }], "artifacts": [{ "id", "step_id", "kind", "content" }] }` — no field
in this response implies any action was taken on domain data (FR-015).

**404** No Project access, or run not found.

## GET /api/projects/{project_id}/agents/runs

Lists runs for a Project (any authorized member, not only the original requester, per FR-010).

**200** `[{ "id", "status", "agent_id", "requested_by", "created_at" }]`

**404** No Project access.
