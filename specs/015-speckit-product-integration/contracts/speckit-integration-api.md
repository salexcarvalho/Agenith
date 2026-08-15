# API Contract: SpecKit Product Integration

All endpoints require an authenticated session plus Project-membership authorization.
Non-enumerating 404 applies when the caller has no Project access at all (FR-015). 403 applies
when access is established but the caller's Project role lacks `speckit:context:manage` or
`speckit:export:request` (mirrors 006-014's established authorization-error precedent — 404 hides
whether the Project exists, 403 is used once membership itself is already known to the caller).

Paths below reflect the actual `main.py` router-registration convention (no `/api/` prefix — the
originally-drafted paths used one; same correction made by every contract from 009 onward).

## POST /projects/{project_id}/speckit/contexts

Body: `{ "idea_ids": [...], "task_ids": [...] }` — only approved-state ids are accepted (FR-002).

**201** `{ "id", "content_snapshot", "assembled_by", "created_at" }`.

**400** `content_not_approved` — an included id references non-approved content.

**404** No Project access.

## GET /projects/{project_id}/speckit/contexts/{context_id}

**200** Context representation (unchanged since creation, FR-003).

**404** No Project access, or context not found.

## POST /projects/{project_id}/speckit/contexts/{context_id}/draft-assistance

Body: `{ "instruction": "..." }`.

**201** `{ "id", "suggested_content", "status": "pending" }` — an agent run (012) executed at
GENERATE risk class.

**200 (degraded)** If the underlying gateway (011) fails, returns a clear failure indicator rather
than a 500, and the context itself is unaffected (FR-006).

## POST /projects/{project_id}/speckit/draft-suggestions/{suggestion_id}/decide

Body: `{ "decision": "accept"|"decline" }`.

**200** Updated suggestion; if accepted, the context's `content_snapshot` is amended to include it
(the only case where `content_snapshot` changes post-creation, since accepting a suggestion is
itself part of assembling the context prior to it being finalized in an export — FR-005 governs
this, not FR-003, which governs post-export immutability of the export's own final content).

## POST /projects/{project_id}/speckit/contexts/{context_id}/export

Requests final export. Internally calls 013's `check_policy(risk_class=INTERNAL_WRITE, ...)`.

**202** `{ "approval_request_id", "status": "pending_approval" }` — export not yet produced
(FR-008).

**404** No Project access, or context not found.

*(Note: when 013's resolved policy is AUTO/SUPERVISED rather than the HUMAN_REQUIRED default, this
endpoint may instead return 201 with the finalized export directly — the response shape depends on
013's policy resolution, not a separate code path in this feature.)*

## GET /projects/{project_id}/speckit/exports

Lists finalized exports (version history, FR-012).

**200** `[{ "id", "version_label", "created_at", "approval_request_id" }]`

**404** No Project access.

## GET /projects/{project_id}/speckit/exports/{export_id}

**200** `{ "id", "context_id", "approval_request_id", "export_content", "version_label",
"created_at" }` — content identical across repeated calls (FR-013).

**404** No Project access, or export not found.
