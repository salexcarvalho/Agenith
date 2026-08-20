# Quickstart — Guest Scoped Invite (037)

## Scenario 1 — Guest in (US1)
Invite with role GUEST via 027 (propose+approve) → guest sees brainstorm, creates a card,
comments an idea. Role selector shows GUEST.

## Scenario 2 — Everything else out (US2)
Same guest: idea create/transition, board/task create, file list/upload, agent run, approval
decide, memory manage, github issue → all denied fail-closed (404/403 per existing contract).

## Expected Outcome
`scripts/validate/run.py 037` green (fully live).
