# API Contract: AI Gateway, Usage & Cost

All endpoints require an authenticated session. Invocation and usage-query endpoints require
standard Project/Workspace membership (004's capability matrix). Pricing metadata management
requires Organization OWNER (010's precedent).

## POST /api/projects/{project_id}/ai/invoke

Internal-trigger invocation endpoint (this feature's only exercised caller until 012 exists). Body:
`{ "provider", "model_id", "messages": [...], "stream": false }`.

**200** `{ "content", "finish_reason", "input_tokens", "output_tokens", "usage_record_id" }`
(FR-001).

**200 (stream)** Server-sent chunks, normalized shape, terminated by a final chunk containing
`usage_record_id`.

**403** `model_not_eligible` — model outside caller's effective catalog (010) (FR-003). No usage
record created (FR-007).

**502** `provider_call_failed` — normalized error after bounded retry exhausted (FR-004, FR-005).
Usage record IS created reflecting the failure (FR-006).

## GET /api/projects/{project_id}/ai/usage

Lists usage records for a Project. Query params: `provider`, `model_id`, date range.

**200** `[{ "id", "provider", "model_id", "input_tokens", "output_tokens", "latency_ms", "status",
"estimated_cost", "estimated_cost_available": true|false, "user_id", "created_at" }]` — `
estimated_cost` is explicitly paired with an availability flag so "no pricing configured" is never
confused with "$0" (FR-009).

**404** No Project access.

## GET /api/organizations/{org_id}/ai/usage-dashboard

Aggregated usage/cost dashboard. Query params: `scope` (`organization`|`workspace`|`project`),
`scope_id`.

**200** `{ "total_by_provider": [...], "total_by_model": [...], "total_by_user": [...],
"total_estimated_cost", "cost_is_estimate": true, "period" }` — `cost_is_estimate` is always `true`,
present on every response, reinforcing FR-010's labeling requirement structurally, not just in UI
copy.

**404** No access to the requested scope.

## POST /api/organizations/{org_id}/ai/pricing

Body: `{ "provider", "model_id", "input_token_rate", "output_token_rate" }`.

**201** Pricing metadata representation.

**403** Requester is not this Organization's OWNER.

## GET /api/organizations/{org_id}/ai/pricing

**200** `[{ "provider", "model_id", "input_token_rate", "output_token_rate", "updated_at" }]`.

**403** Requester is not this Organization's OWNER (pricing configuration is an administrator
surface, mirroring 010's catalog-admin view).
