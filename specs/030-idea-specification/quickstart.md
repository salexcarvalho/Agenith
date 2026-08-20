# Quickstart — Idea Specification (030)

## Prerequisites
`make dev-up`; enabled model; Idea in APPROVED state (006 transitions).

## Scenario 1 — Draft from a viable idea (US1)
1. POST specifications on an APPROVED idea → 201 draft v1; all 9 sections non-empty;
   run completed with usage.
2. Same POST on a DRAFT idea → 409 idea_not_approved. No model → 422. Empty section in
   model output → 502 invalid_model_output, no draft row in `draft` status.

## Scenario 2 — Edit and approve (US2)
1. PATCH one section → 200; reload → edit persisted; version unchanged.
2. Approve under AUTO policy → 200 current; GET idea → state PLANNED.
3. With default policy (HUMAN_REQUIRED): approve → 202; approver decides; re-approve →
   200. Idea activity shows the transition attributed to the approver.
4. PATCH on the current version → 409 specification_immutable.

## Scenario 3 — Versions (US3)
1. New draft on an idea with a current spec → 201 v2 draft; current stays v1.
2. Approve v2 → v1 superseded, v2 current; GET list shows both, lineage intact.

## Scenario 4 — Authorization
VIEWER: reads versions; every mutation → 404. Non-member: everything 404.

## Expected Outcome
`scripts/validate/run.py 030` green (provider-boundary scenarios live; happy path via
stubbed integration tests, same discipline as 029).
