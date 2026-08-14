# API Contract: Project Memory

All endpoints require an authenticated session plus Project-membership authorization. Grant
creation/revocation requires administrator access to both Projects involved (FR-009).
Non-enumerating 404 applies throughout (FR-014).

## GET /api/projects/{project_id}/memory

Same-Project memory retrieval only (research.md Decision 1's `get_project_memory`).

**200** `[{ "id", "content", "source_run_id", "source_agent_id", "created_at" }]` — expired/deleted
records excluded (FR-011, FR-012).

**404** No Project access.

## GET /api/projects/{project_id}/memory/from/{source_project_id}

Grant-mediated cross-project retrieval (`get_granted_cross_project_memory`).

**200** Same shape as above — empty array if no active grant exists (FR-005, never an error, since
"no grant" is a normal, expected state, not a failure).

**404** No access to `project_id`.

## DELETE /api/projects/{project_id}/memory/{record_id}

**204** No content. Auditable (FR-012).

**404** No Project access, or record not found.

## PUT /api/projects/{project_id}/memory/retention-policy

Body: `{ "window_days": 90 | null }`.

**200** Updated policy.

**403** Requester lacks the permitted scope.

## POST /api/memory/grants

Body: `{ "source_project_id", "target_project_id", "reason" }`.

**201** `{ "id", "source_project_id", "target_project_id", "granted_by", "reason", "created_at" }`.

**403** Requester lacks governing administrator access to both Projects (FR-006, FR-009).

## DELETE /api/memory/grants/{grant_id}

Revokes (sets `revoked_at`), does not hard-delete (audit trail preserved).

**204** No content.

**403** Requester lacks governing administrator access.

**404** Grant not found, or already revoked.

## GET /api/projects/{project_id}/memory/grants

Lists grants where this Project is source or target.

**200** `[{ "id", "source_project_id", "target_project_id", "reason", "created_at", "revoked_at" }]`

**404** No Project access.
