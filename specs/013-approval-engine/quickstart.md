# Quickstart: Approval Engine

## Prerequisites

- 004's design artifacts available. A Project with a PROJECT_MANAGER and at least one member with
  `ProjectMembership.approver = true`.

## Validation Scenario 1 — Policy configuration and floor enforcement (User Story 1)

1. As an authorized administrator, `PUT .../approvals/policy/INTERNAL_WRITE` with `{
   "autonomy_level": "SUPERVISED" }` — expect 200.
2. Attempt `PUT .../approvals/policy/DESTRUCTIVE` with `{ "autonomy_level": "AUTO" }` — expect 400
   `policy_floor_violation`.
3. `GET .../approvals/policy` for a never-configured risk class (e.g., `EXTERNAL_WRITE`) — expect
   `is_default: true`, `autonomy_level: "HUMAN_REQUIRED"` (FR-004).

## Validation Scenario 2 — Policy-check outcomes (User Story 2)

1. `POST /internal/approvals/check` with `risk_class: GENERATE` (default AUTO) — expect
   `outcome: "proceed"`, `request_id: null`.
2. Repeat with `risk_class: INTERNAL_WRITE` (Scenario 1's SUPERVISED) — expect
   `outcome: "proceed_with_log"`.
3. Repeat with `risk_class: EXTERNAL_WRITE` (default HUMAN_REQUIRED) — expect
   `outcome: "blocked_pending_approval"`, `request_id` populated.
4. Set a risk class's policy to autonomy_level `READ_ONLY` (a hard ceiling — `READ_ONLY` is an
   `AutonomyLevel`, not a `RiskClass`; do not confuse it with the `READ` risk class), repeat —
   expect `outcome: "blocked_unconditionally"`, `request_id: null`. An actually-unrecognized
   `risk_class` value must return 400 `invalid_risk_class`, never a raw 500.

## Validation Scenario 3 — Approval decision lifecycle (User Story 3)

1. Using Scenario 2 step 3's `request_id`, as the PROJECT_MANAGER, `POST .../decisions` with `{
   "decision": "approve", "rationale": "reviewed, looks fine" }` — expect 201, request `status:
   approved`.
2. Attempt the same decision again — expect 403 `request_not_pending`.
3. Create a new pending request where `initiating_actor_id` equals the PROJECT_MANAGER's own id;
   attempt to decide it as that same PROJECT_MANAGER — expect 403 `self_approval_rejected`.
4. As a Project member with neither PROJECT_MANAGER nor `approver` status, attempt a decision —
   expect 403.

## Validation Scenario 4 — Cancellation hook (Edge Cases)

1. Create a pending request; call `POST .../cancel` — expect 200, `status: cancelled`.
2. Attempt a decision against the cancelled request — expect 403 `request_not_pending`.

## Expected Outcome

All scenarios pass with zero AUTO/SUPERVISED configurations ever accepted for DESTRUCTIVE/
SECURITY_SENSITIVE, zero self-approved decisions, and every decision carrying a rationale.
