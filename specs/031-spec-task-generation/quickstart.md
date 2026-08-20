# Quickstart — Spec Task Generation (031)

## Prerequisites
`make dev-up`; enabled model; Idea with a current Specification (030 flow); a board.

## Scenario 1 — Generate (US1)
1. POST task-plans on the idea → 201 proposed, ≥1 entry, run traceable.
2. No current spec → 409 no_current_specification. No model → 422. Empty-title output →
   502 invalid_model_output, plan `failed`, zero entries applied.
3. Board untouched: no new tasks.

## Scenario 2 — Review and apply (US2)
1. PATCH an entry title; mark another removed.
2. Apply to board/column under AUTO policy → 200; tasks exist in the column with the
   edited title; removed entry created nothing; reporter = applier; each task's spec ref
   resolves to the specification version.
3. Default policy: apply → 202; approve via 013; re-apply → 200.
4. Apply with a deleted column → 422 invalid_target; zero tasks created (atomicity).

## Scenario 3 — Re-generate (US3)
1. New generation with a proposed plan → old plan superseded.
2. Applied plans stay immutable history with their created_task_ids.

## Scenario 4 — Authorization
VIEWER reads plans; every mutation 404. Non-member: 404 on everything.

## Expected Outcome
`scripts/validate/run.py 031` green (same live/stubbed split as 029/030).
