# Contract: Ideas Endpoints

All endpoints require a valid session (`get_current_session`, reused) plus a capability check
against 004's extended capability matrix (`idea:create`, `idea:edit`, `idea:transition`,
`idea:comment`, `idea:archive`). Unauthorized requests get **404** (non-enumeration, FR-017),
consistent with 003/004's discipline.

Error responses: `{"error": {"code": "...", "message": "..."}}`.

## `POST /projects/{project_id}/ideas`

**Request**: `{"title": string, "description"?: string, "tags"?: string[]}`

**Response 201**: `{"id": string, "project_id": string, "title": string, "state": "DRAFT", ...}`
(FR-001, FR-002)

**Response 404**: caller lacks `idea:create` capability for the Project.

**Response 422**: empty/over-max-length title.

## `GET /projects/{project_id}/ideas`

**Response 200**: `{"ideas": [{"id": string, "title": string, "state": string, "tags": string[],
"created_by": string, "created_at": string}]}` — Ideas the caller has Project access to see.

## `GET /ideas/{id}`

**Response 200**: full Idea detail.

**Response 404**: caller lacks access, or Idea does not exist.

## `PATCH /ideas/{id}`

**Request**: `{"title"?: string, "description"?: string, "tags"?: string[]}`

**Response 200**: updated Idea. (FR-003)

**Response 409**: `{"error": {"code": "idea_state_immutable_fields", ...}}` if attempted on a
terminal-state Idea beyond what's allowed (fields remain editable per FR-003's "non-terminal state"
scoping — terminal-state Ideas reject this endpoint entirely, not just specific fields).

**Response 404**: caller lacks `idea:edit`, or Idea does not exist.

## `POST /ideas/{id}/transition`

**Request**: `{"to_state": "PROPOSED" | "IN_REVIEW" | "APPROVED" | "PLANNED" | "IN_EXECUTION" |
"DONE" | "REJECTED" | "ARCHIVED", "rationale"?: string}`

**Response 200**: `{"id": string, "state": string}` — updated Idea, and creates an `IdeaTransition`
row (FR-004, FR-007).

**Response 404**: caller lacks `idea:transition` capability.

**Response 409**: `{"error": {"code": "invalid_transition", "from_state": string, "to_state":
string}}` — not a valid edge in the lifecycle graph, or the Idea is already in a terminal state
(FR-005), or a concurrent transition already changed the Idea's state since the caller last read it
(FR-012, optimistic concurrency).

## `POST /ideas/{id}/comments`

**Request**: `{"body": string}`

**Response 201**: `{"id": string, "idea_id": string, "author_user_id": string, "body": string,
"created_at": string}` (FR-009) — allowed regardless of Idea state, including terminal states.

**Response 404**: caller lacks `idea:comment` capability, or Idea does not exist.

## `PATCH /ideas/{id}/comments/{comment_id}`

**Request**: `{"body": string}`

**Response 200**: updated comment, `edited_at` set (FR-011).

**Response 403**: caller is not the comment's author.

## `DELETE /ideas/{id}/comments/{comment_id}`

**Response 200**: `{"status": "deleted"}` — soft-delete, `deleted_at` set (FR-011, data-model.md).

**Response 403**: caller is not the comment's author.

## `GET /ideas/{id}/activity`

**Response 200**: `{"events": [{"type": "created" | "transition" | "comment", "actor_user_id":
string, "timestamp": string, ...type-specific fields}]}` — merged chronological timeline (FR-010).
A freshly created Idea returns exactly one `created` event (Edge Cases).
