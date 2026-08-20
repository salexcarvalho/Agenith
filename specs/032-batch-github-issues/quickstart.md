# Quickstart — Batch GitHub Issues (032)

## Prerequisites
`make dev-up`; GitHub connection + repository link (016; client stubbed for live runs).

## Scenario 1 — Batch under AUTO policy (US1)
1. Create 3 tasks; POST issue-batches with their ids → 200; 3 outcomes "created";
   each task's github ref present; issue bodies carry the traceability footer.
2. Include an already-linked task → 400 task_already_linked, nothing created.
3. 31 ids → 400 batch_too_large. Empty → 422 (schema boundary rejects an empty list).

## Scenario 2 — Default policy blocks (US1)
POST → 202; zero GitHub calls; approve via 013; POST again → 200.

## Scenario 3 — Partial failure (US1)
With the GitHub stub failing for one task: batch → 200 with 2 created + 1 failed; the
failed task has no ref row and can be retried in a new batch.

## Scenario 4 — Branch suggestion (US2)
GET task → `branch_suggestion` matches `feature/<ref8>-<slug>`; regenerating is
deterministic; non-ASCII title falls back to the ref.

## Expected Outcome
`scripts/validate/run.py 032` green (guards/RBAC live; GitHub boundary stubbed in
integration tests, same split as 016's own validator).
