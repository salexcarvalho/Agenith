# Contract: Boards & Tasks Endpoints

All endpoints require a valid session plus a capability check against 004's extended matrix
(`board:create`, `board:edit`, `task:create`, `task:edit`, `task:move`, `task:comment`, etc.).
Unauthorized requests get **404** (non-enumeration, FR-019).

Error responses: `{"error": {"code": "...", "message": "..."}}`.

## `POST /projects/{project_id}/boards`

**Request**: `{"name": string}`

**Response 201**: `{"id": string, "name": string, "columns": [{"id": string, "name": string,
"position": string}]}` — default 5-column template (FR-001).

## `GET /projects/{project_id}/boards`

**Response 200**: `{"boards": [{"id": string, "name": string}]}`

## `GET /boards/{id}`

**Response 200**: `{"id": string, "name": string, "columns": [...]}` — same shape as the creation
response. Added during 019-mobile-project-work: no route let a client re-read a Board's columns
after creation (`POST` was the only place they were ever returned) — a gap affecting Web equally,
not a mobile-specific addition.

**Response 404**: Board does not exist, or caller lacks Project membership.

## `GET /boards/{id}/tasks`

**Response 200**: `[...]` — list of full Task detail objects (same shape as `GET /tasks/{id}`),
ordered by position. Added during 019-mobile-project-work alongside `GET /boards/{id}` for the
same reason — no endpoint listed a Board's Tasks together; only single-Task `GET /tasks/{id}`
existed.

**Response 404**: Board does not exist, or caller lacks Project membership.

## `PATCH /boards/{id}/columns`

**Request**: `{"columns": [{"id"?: string, "name": string, "position"?: string, "wip_limit"?:
number | null}]}` — bulk column rename/reorder/WIP-limit update (FR-003).

**Response 200**: updated column list.

## `DELETE /boards/{id}/columns/{column_id}`

**Response 200**: `{"status": "deleted"}`

**Response 409**: `{"error": {"code": "column_has_tasks", "task_count": number}}` (FR-004)

## `POST /boards/{id}/tasks`

**Request**: `{"column_id": string, "title": string, "description"?: string, "priority"?: string,
"assignee_ids"?: string[], "due_date"?: string, "labels"?: string[], "idea_id"?: string}`

**Response 201**: full Task detail, `reporter_id` set to caller (FR-005).

**Response 409**: `{"error": {"code": "cross_project_idea_link"}}` if `idea_id` references an Idea
in a different Project (FR-014).

**Response 422**: empty/over-max title.

## `GET /tasks/{id}`

**Response 200**: full Task detail including assignees, checklist, position.

**Response 404**: caller lacks access, or Task does not exist.

## `PATCH /tasks/{id}`

**Request**: `{"title"?: string, "description"?: string, "priority"?: string, "assignee_ids"?:
string[], "due_date"?: string, "labels"?: string[]}` (FR-006)

**Response 200**: updated Task.

## `POST /tasks/{id}/move`

**Request**: `{"column_id": string, "position": string}` — `position` is the rank value relative to
neighbors (research.md Decision 1).

**Response 200**: `{"id": string, "column_id": string, "position": string}` (FR-007)

**Response 409**: `{"error": {"code": "wip_limit_exceeded", "limit": number}}` (FR-008) or
`{"error": {"code": "stale_position"}}` if a concurrent move already changed the Task's position
since the caller last read it (FR-009).

## `POST /tasks/{id}/checklist`

**Request**: `{"text": string}`

**Response 201**: `{"id": string, "text": string, "completed": false, "position": string}`

## `PATCH /tasks/{id}/checklist/{item_id}`

**Request**: `{"text"?: string, "completed"?: boolean, "position"?: string}`

**Response 200**: updated item.

## `POST /tasks/{id}/comments`, `PATCH .../comments/{comment_id}`, `DELETE .../comments/{comment_id}`

Same shape as 006's `IdeaComment` endpoints (flat, author-only edit/delete, soft-delete).

## `POST /tasks/{id}/dependencies`

**Request**: `{"blocked_task_id": string}` — declares `id` blocks `blocked_task_id`.

**Response 201**: `{"id": string, "blocking_task_id": string, "blocked_task_id": string}`

**Response 409**: `{"error": {"code": "dependency_cycle"}}` (FR-012)

## `GET /tasks/{id}/activity`

**Response 200**: `{"events": [{"type": "created" | "moved" | "checklist" | "comment" |
"dependency", "actor_user_id": string, "timestamp": string, ...}]}` — merged chronological timeline
(FR-013), mirrors 006's `GET /ideas/{id}/activity` shape.
