# API Contract: GitHub Integration

All endpoints require an authenticated session. Connection management requires Organization OWNER
(010's precedent) — 403 if the caller is a member but not OWNER, 404 if no Organization access at
all. Repository/issue endpoints require Project membership plus the relevant
`integrations:github:link`/`integrations:github:create_issue` capability — 404 applies when the
caller has no Project access at all (FR-016), consistent with 006-015's non-enumeration precedent.

Paths below reflect the actual `main.py` router-registration convention (no `/api/` prefix — the
originally-drafted paths used one; same correction made by every contract from 009 onward).

## POST /organizations/{org_id}/integrations/github/connection

Body: `{ "access_token" }`.

**201** `{ "id", "masked_display", "github_account_login", "connected_by", "created_at" }` — never
the raw token (FR-002).

**403** Requester is not this Organization's OWNER.

## DELETE /organizations/{org_id}/integrations/github/connection

Revokes. Existing `GithubRepositoryLink`/`TaskGithubRef` rows remain readable (Edge Cases).

**204** No content.

**403** Requester is not this Organization's OWNER.

## POST /projects/{project_id}/integrations/github/repositories

Body: `{ "repository_owner", "repository_name" }`.

**201** Link representation.

**400** `no_active_connection` — Organization has no active GitHub connection.

**404** No Project access.

## GET /projects/{project_id}/integrations/github/repositories

**200** `[{ "id", "repository_owner", "repository_name", "linked_by", "created_at" }]`

**404** No Project access.

## POST /tasks/{task_id}/integrations/github/draft

Body: `{ "instruction": "..." }` (optional, for AI assistance) or `{ "title", "body" }` (manual).

**201** `{ "task_id", "title", "body", "status": "draft" }` — no `external_id` yet (FR-006).

**400** `no_repository_linked` — Task's Project has no linked repository (FR-004).

## POST /tasks/{task_id}/integrations/github/issue

Body: `{ "title", "body" }` — the content to submit. research.md Decision 3 means no `TaskGithubRef`
row (and so no persisted draft) exists until a successful GitHub call; the `/draft` endpoint only
ever returns a suggestion for client-side review/editing (FR-006), never a server-stored draft
record — so the actual title/body to create must be supplied fresh here, not read back from a
prior `/draft` call. Internally calls 013's `check_policy(risk_class=EXTERNAL_WRITE, ...)`; when
that resolves `blocked_pending_approval`, the title/body/repository-link target are stashed in the
resulting `ApprovalRequest.action_context` (013's own existing field) so a later approval can
finalize the same submission without re-supplying it (mirrors 015's poll-on-read pattern for its
own approval-gated export).

**202** `{ "approval_request_id", "status": "pending_approval" }` — no GitHub call made yet
(FR-008).

**201 (if policy resolves AUTO/SUPERVISED)** `{ "external_id", "external_url", "status":
"created" }` — GitHub call already made.

**400** `duplicate_issue_link` — Task already has an active `TaskGithubRef` (FR-012).

**502** `github_call_failed` — GitHub API error after approval; no `TaskGithubRef` row written
(FR-011).

## GET /tasks/{task_id}/integrations/github/issue

**200** `{ "external_id", "external_url", "status", "repository_link_id" }` or `404` if no
`TaskGithubRef` exists yet for this Task — current issue status (FR-014), always presented with a
"GitHub reflects, Agenith is source of truth" indicator in the UI layer (FR-013, not itself an API
field but a UI-rendering requirement).

**404** No Task/Project access, or no linked issue.
