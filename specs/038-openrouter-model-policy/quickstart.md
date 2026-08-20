# Quickstart — OpenRouter + Model Policy (038)

## Scenario 1 — OpenRouter (US1)
Credential sk-or-... accepted (bad format rejected); enabled OpenRouter model invoked through
the gateway (stubbed transport) returns normalized output + usage record.

## Scenario 2 — Policy (US2)
Catalog A,B,C: policy default=B → run uses B. Override agent X→C → X uses C. Fallback=D with
primary provider failing → exactly one retry with D, step notes fallback. Disabled entry in
PUT → 400 entry_not_eligible. No policy → first enabled (legacy).

## Expected Outcome
`scripts/validate/run.py 038` green (policy CRUD/validation live; provider calls stubbed —
same split as 010/011).
