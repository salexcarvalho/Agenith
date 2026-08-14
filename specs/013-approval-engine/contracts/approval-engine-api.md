# API Contract: Approval Engine

All endpoints require an authenticated session. Policy configuration requires the permitted-scope
administrator role (Assumptions). Request/decision endpoints require Project membership plus,
for decisions, eligible-approver status (FR-007).

## PUT /api/{scope_type}/{scope_id}/approvals/policy/{risk_class}

Body: `{ "autonomy_level" }`.

**200** Updated policy.

**400** `policy_floor_violation` — attempted AUTO/SUPERVISED for DESTRUCTIVE/SECURITY_SENSITIVE
(FR-003).

**403** Requester lacks administrator scope.

## GET /api/{scope_type}/{scope_id}/approvals/policy

**200** `[{ "risk_class", "autonomy_level", "is_default": true|false }]` — `is_default` distinguishes
an explicitly configured row from FR-004's fallback (not persisted, computed at read time).

**404** No access to scope.

## POST /api/internal/approvals/check *(internal-only, not user-facing — this feature's own test
trigger, mirroring 011's minimal-internal-trigger precedent since no real caller exists yet)*

Body: `{ "risk_class", "project_id", "actor_id", "action_context" }`.

**200** `{ "outcome": "proceed"|"proceed_with_log"|"blocked_pending_approval"|"blocked_unconditionally",
"request_id": "..." | null }`.

## GET /api/projects/{project_id}/approvals/requests

Lists requests (any authorized Project member may view, per non-enumeration/general read access;
FR-007 gates decision, not visibility).

**200** `[{ "id", "risk_class", "status", "initiating_actor_id", "created_at" }]`

**404** No Project access.

## GET /api/projects/{project_id}/approvals/requests/{request_id}

**200** `{ "id", "risk_class", "action_context", "initiating_actor_id", "status", "decisions": [{
"approver_id", "decision", "rationale", "created_at" }] }`

**404** No Project access, or request not found.

## POST /api/projects/{project_id}/approvals/requests/{request_id}/decisions

Body: `{ "decision": "approve"|"reject", "rationale" }`.

**201** Decision representation; request `status` updated to terminal.

**400** `rationale_required` — empty rationale.

**403** `self_approval_rejected` (FR-008), or requester is not an eligible approver (FR-007), or
request already terminal (`request_not_pending`).

**404** No Project access, or request not found.

## POST /api/projects/{project_id}/approvals/requests/{request_id}/cancel

Called by the originating feature's cancellation hook (FR-012), not typically a direct human
action.

**200** Request `status` updated to `cancelled`.

**409** Request already terminal.

**404** No Project access, or request not found.
