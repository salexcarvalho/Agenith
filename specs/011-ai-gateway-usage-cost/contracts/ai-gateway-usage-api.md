# API Contract: AI Gateway, Usage & Cost

All endpoints require an authenticated session. Invocation and usage-query endpoints require
standard Project/Workspace membership (004's capability matrix) — no new AI-specific capability.
Pricing metadata management requires Organization OWNER (010's precedent, reuses
`AI_CREDENTIAL_MANAGE`).

Note: no route in this codebase uses an `/api/` prefix (verified against `main.py`'s router
registrations across features 002-010) — paths below reflect the actual implementation, not the
originally-drafted `/api/`-prefixed paths (same correction made by 009's and 010's contracts).

## POST /projects/{project_id}/ai/invoke

Internal-trigger invocation endpoint (this feature's only exercised caller until 012 exists). Body:
`{ "provider", "model_id", "messages": [...], "stream": false }`.

**200** `{ "content", "finish_reason", "input_tokens", "output_tokens", "usage_record_id" }`
(FR-001).

**200 (stream)** `text/event-stream`, each event a normalized JSON chunk (`{"delta", "done"}`),
terminated by a final chunk with `"done": true` carrying `usage_record_id` and `finish_reason`.
Implementation note: streaming is normalized at the gateway layer by chunking the adapter's
complete response, not by parsing each provider's native token-by-token SSE format live — no real
provider credentials/network exist in this environment, and Decision 2's normalization goal is
satisfied either way (the client sees the same chunk shape regardless of provider).

**403** `model_not_eligible` — model outside caller's effective catalog (010) (FR-003). No usage
record created (FR-007).

**404** No Project access (non-enumerating, consistent with 006-009's Project-membership pattern).

**502** `provider_call_failed` — normalized error after bounded retry exhausted (FR-004, FR-005).
Usage record IS created reflecting the failure (FR-006).

## GET /projects/{project_id}/ai/usage

Lists usage records for a Project. Query params: `provider`, `model_id`.

**200** `{ "records": [{ "id", "provider", "model_id", "input_tokens", "output_tokens",
"latency_ms", "status", "estimated_cost", "estimated_cost_available": true|false, "user_id",
"created_at" }] }` — `estimated_cost` is explicitly paired with an availability flag so "no pricing
configured" is never confused with "$0" (FR-009).

**404** No Project access.

## GET /organizations/{org_id}/ai/usage-dashboard

Aggregated usage/cost dashboard. Query params: `scope` (`organization`|`workspace`|`project`,
default `organization`), `scope_id` (required when `scope` is `workspace`/`project`).

**200** `{ "total_by_provider": [...], "total_by_model": [...], "total_by_user": [...],
"total_estimated_cost", "cost_is_estimate": true }` — `cost_is_estimate` is always `true`, present
on every response, reinforcing FR-010's labeling requirement structurally, not just in UI copy.

**404** No access to the Organization, or to the requested `scope`/`scope_id`.

## POST /organizations/{org_id}/ai/pricing

Body: `{ "provider", "model_id", "input_token_rate", "output_token_rate" }`. Rates are cost per
1,000 tokens (a plan-level unit-scaling detail per data-model.md).

**201** Pricing metadata representation.

**404** No access to the Organization.

**403** Requester is not this Organization's OWNER.

## GET /organizations/{org_id}/ai/pricing

**200** `{ "entries": [{ "provider", "model_id", "input_token_rate", "output_token_rate",
"updated_at" }] }`.

**404** No access to the Organization.

**403** Requester is not this Organization's OWNER (pricing configuration is an administrator
surface, mirroring 010's catalog-admin view).
