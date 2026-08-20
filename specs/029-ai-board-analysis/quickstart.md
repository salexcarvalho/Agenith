# Quickstart — AI Board Analysis (029)

## Prerequisites

- `make dev-up`; a Workspace with an enabled model in the catalog (010) and a provider
  credential (BYOK). For deterministic validation, the harness stubs the provider call.

## Validation Scenario 1 — Analyze and review (US1)

1. Create a project, add 4+ brainstorm cards (mix of idea-linked and free-form).
2. POST `/projects/{id}/brainstorm/analyses` → 201, status `proposed`; run visible in
   `/projects/{id}/agents/runs` with artifact + usage record.
3. GET `/analyses/current` → every card appears exactly once, each entry has a
   non-empty justification; board cards unchanged (no lanes created, lane_id null).
4. Empty board → 400 `board_empty`. No enabled model → 422 `no_model_configured`.

## Validation Scenario 2 — Apply as human decision (US2)

1. Rename a group before applying → PATCH group → 200, name updated.
2. Apply with a per-card mix (accept some, reject others) → 200; accepted cards now
   assigned to created/reused lanes (028), rejected untouched; `applied_by` = caller.
3. Set project policy INTERNAL_WRITE → HUMAN_REQUIRED; apply → 202
   `blocked_pending_approval`; approve via 013 → apply proceeds.
4. Idea-linked applied card → idea activity contains `idea_classified` with the
   justification and run id.
5. Group name matching an existing lane (case-insensitive) → cards join that lane, no
   duplicate.

## Validation Scenario 3 — Re-run and supersession (US3)

1. With a `proposed` analysis, trigger again → 409 `analysis_running`? No — 409 only
   while `running`; with `proposed`, the new trigger completes and the old one becomes
   `superseded` (FR-019). Assert both behaviors: busy during `running`, supersession
   after completion.
2. Both runs listed with artifacts; superseded analysis no longer applies (409
   `analysis_not_applicable`).
3. Delete a card after analysis, apply → 200 with that entry in `skipped`, rest applied.

## Validation Scenario 4 — Authorization boundaries

1. VIEWER: can GET the proposal; POST analyses / PATCH group / apply / dismiss →
   404/403 (capability-shielded).
2. Member who loses `BRAINSTORM_CARD_EDIT` between trigger and apply cannot apply
   (FR-017).

## Expected Outcome

All scenarios pass against the live stack via `scripts/validate/run.py 029`
(check_029, added with this feature).
