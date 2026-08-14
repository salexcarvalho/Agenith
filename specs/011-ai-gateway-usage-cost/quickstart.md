# Quickstart: AI Gateway, Usage & Cost

## Prerequisites

- 010's design artifacts available. A Project whose Workspace has at least one enabled model in its
  effective catalog (010's `GET /effective-catalog`), with a live provider credential configured.

## Validation Scenario 1 — Invocation and normalization (User Story 1)

1. `POST /api/projects/{project_id}/ai/invoke` with an eligible `model_id` and a minimal prompt —
   expect 200, normalized `content`/`finish_reason`.
2. Repeat with a `model_id` NOT in the Workspace's effective catalog — expect 403
   `model_not_eligible`, and confirm (via Scenario 2) no usage record was created for this attempt.
3. Simulate a provider timeout (test double) — expect a normalized 502 `provider_call_failed` after
   bounded retries, not an unbounded hang.

## Validation Scenario 2 — Usage capture (User Story 2)

1. After Scenario 1 step 1, `GET /api/projects/{project_id}/ai/usage` — expect exactly one record
   matching the invocation's provider/model/tokens/latency.
2. After Scenario 1 step 2 (rejected invocation), repeat the usage query — expect no new record
   (FR-007).
3. After Scenario 1 step 3 (failed invocation), repeat the usage query — expect one record with
   `status: "failure"`.
4. As a user without Project access, attempt the usage query — expect 404.

## Validation Scenario 3 — Cost estimation (User Story 3)

1. `POST /api/organizations/{org_id}/ai/pricing` with rates for the model used in Scenario 1.
2. Re-invoke the gateway (Scenario 1 step 1) — expect the new usage record's `estimated_cost`
   populated, `estimated_cost_available: true`.
3. Invoke with a model that has no pricing metadata — expect `estimated_cost_available: false`,
   `estimated_cost: null` (never `0`).
4. Change the pricing rate, then re-query the first usage record from step 2 — expect its
   `estimated_cost` unchanged (FR-011).

## Validation Scenario 4 — Dashboard (User Story 4)

1. `GET /api/organizations/{org_id}/ai/usage-dashboard?scope=project&scope_id={project_id}` —
   expect aggregates matching Scenario 2's records, `cost_is_estimate: true` present.
2. As a user without access to the Organization, attempt the same — expect 404.

## Expected Outcome

All scenarios pass with zero usage records created for rejected (pre-dispatch) invocations, zero
usage records ever updated after creation, and every cost figure carrying an explicit estimate
label.
