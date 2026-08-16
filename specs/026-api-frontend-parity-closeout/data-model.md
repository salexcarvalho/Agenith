# Phase 1 Data Model: API-Frontend Parity Closeout

No new entities, tables, or backend fields. This documents the **frontend DTO additions**
needed to consume response shapes the backend already returns (confirmed against current
router source), plus one real finding requiring a small backend authorization fix.

## Frontend DTO additions (no backend change)

- `WorkspaceMemberDto` (`membersClient.ts`): no new fields; `updateWorkspaceMember` reuses the
  existing shape, mirroring `updateOrganizationMember`.
- `IdeaCommentDto` (new, `ideasClient.ts`): `{ id, body, author_user_id, edited_at, deleted_at }`
  — parsed from the existing `GET /ideas/{id}/activity` comment-type event's `data` field
  (`comment_id`, `body`, `edited_at`, `deleted_at` are already present server-side, per
  `ideas/application/get_activity_history.py`), not a new endpoint.
- `RequestDetailDto` (`approvalsClient.ts`): already has `initiating_actor_id` and `status` via
  `RequestSummaryDto` — no addition needed, only a new `cancelRequest` function.
- `MemoryRecordDto` (`agentsClient.ts`): already exists (`fetchProjectMemory`) — no addition
  needed, only `deleteMemoryRecord`/`fetchMemoryFrom` functions.
- `ProjectUsageDto` (new, `aiAdminClient.ts`): `{ records: UsageRecordDto[] }` mirroring the
  backend's `UsageListResponse`/`UsageRecordResponse` (`id, provider, model_id, input_tokens,
  output_tokens, latency_ms, status, estimated_cost, estimated_cost_available, user_id,
  created_at`) — the frontend sums `estimated_cost` client-side for a total, same aggregation
  style `UsageDashboard.tsx` already does for the org-wide view.

## Real finding: approval cancellation authorization (fixed in this feature)

`POST /projects/{project_id}/approvals/requests/{request_id}/cancel`
(`approvals/api/router.py::cancel_request_route` →
`approvals/application/cancel_request.py::cancel_request`) currently allows **any Project
member** to cancel **any** pending Approval Request — it checks project membership only, never
that the caller is the request's own `initiating_actor_id`. This is stricter-than-intended per
spec 013's own FR-012 wording ("cancels a request when its originating action is
cancelled/abandoned") and this feature's FR-006 ("let the **initiator** of a pending Approval
Request cancel it"). A non-initiating Project member could currently short-circuit a pending
governed action anyone else started, which is a genuine RBAC gap under Constitution XI (security
by default) and the project's "never silently weaken RBAC" rule — except here it was never
tightened to begin with, so this feature tightens it as part of exposing the action to the UI
correctly (not a schema change, not a new route — an existing route's authorization check).

**Fix**: `cancel_request` gains an `initiating_actor_id` check, raising a new
`NotRequestInitiator` domain error (mapped to `403`) when the actor does not match. A regression
test (`test_cancel_request_forbidden_for_non_initiator`) is added alongside the existing
`RequestNotPending` coverage.
