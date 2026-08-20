# Quickstart — Task Schedule Fields (034)

## Scenario 1 — Fields (US1)
PATCH task {start_date, estimate_days, milestone} → detail reflects; start>due → 400
invalid_schedule (either direction); null clears.

## Scenario 2 — Progress (US2)
PATCH progress 60 → 60; 101/-1 → 422; moving task to last column does NOT change progress.

## Expected Outcome
`scripts/validate/run.py 034` green (fully live — no external boundary).
