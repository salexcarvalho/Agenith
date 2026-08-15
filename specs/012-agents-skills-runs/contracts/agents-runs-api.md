# API Contract: Agents, Skills & Runs

All endpoints require an authenticated session plus Project-membership authorization (004's
capability matrix, extended). Paths below reflect the actual `main.py` router-registration
convention (no `/api/` prefix — the same correction made by 009/010/011's contracts vs. their
originally-drafted paths; no route in this codebase carries an `/api/` prefix).

404 (non-enumerating) applies when the caller has no Project access at all (FR-011). 403 applies
when Project access is established but the specific capability (`agent:enable`/`agent:run`) is
missing — implemented consistently for both enablement mutation and run start (the codebase-wide
precedent that a mutating action is never available to a role lacking its capability, matching
006/007/008/009's own VIEWER-denial pattern rather than 010/011's OWNER-only tier, since agent
enable/run is a standard Project-role-gated action per spec.md's Assumptions section, not an
Organization-admin surface).

## GET /agents/catalog

Lists the fixed built-in catalog (no Project scoping needed — the catalog itself is global/code-
defined, per data-model.md). No authentication/authorization required beyond a valid session —
the catalog is not sensitive and carries no Project-scoped data.

**200** `[{ "id", "name", "version", "skills": [{ "id", "name", "risk_class" }] }]`

## GET /projects/{project_id}/agents/enablements

**200** `[{ "agent_id", "enabled", "enabled_by", "updated_at" }]`

**404** No Project access.

## PATCH /projects/{project_id}/agents/enablements/{agent_id}

Body: `{ "enabled": true|false }`.

**200** Updated enablement.

**400** `unknown_agent` — `agent_id` not in the fixed catalog (FR-002).

**403** Requester lacks `agent:enable` (004's capability check).

**404** No Project access.

## POST /projects/{project_id}/agents/runs

Starts a run. Body: `{ "agent_id", "skill_id", "request_content" }`.

**201** `{ "id", "status", "agent_id", "skill_id", "requested_by", "created_at" }` — `status` is
`"completed"` on return since this feature's run execution is synchronous (research.md Decision 2,
no background job/queue): the run has already finished (or failed) by the time the response is
sent, never left dangling in `"in_progress"`.

**400** `agent_not_enabled` — agent not enabled for this Project (FR-004), or `unknown_agent`.

**403** Requester lacks `agent:run`.

**404** No Project access.

## GET /projects/{project_id}/agents/runs/{run_id}

Full timeline: run + ordered steps + artifacts + context summary + final outcome.

**200** `{ "id", "status", "agent_id", "skill_id", "model_provider", "model_id",
"request_content", "context_summary", "final_outcome_summary", "steps": [{ "id", "sequence",
"kind", "description", "status", "usage_record_id" }], "artifacts": [{ "id", "step_id", "kind",
"content" }] }` — `context_summary` is not in data-model.md's original AgentRun sketch, added to
satisfy FR-017 ("a run's context summary MUST be visible to an authorized inspector"), which had
no other storage location. No field in this response implies any action was taken on domain data
(FR-015).

**403** Requester lacks `agent:run:view`.

**404** No Project access, or run not found.

## GET /projects/{project_id}/agents/runs

Lists runs for a Project (any authorized member, not only the original requester, per FR-010).

**200** `[{ "id", "status", "agent_id", "skill_id", "requested_by", "created_at" }]`

**403** Requester lacks `agent:run:view`.

**404** No Project access.
