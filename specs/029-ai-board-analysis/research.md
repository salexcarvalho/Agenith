# Research — AI Board Analysis (029)

## Decision 1: The proposal is a first-class table, not a parsed run artifact

**Decision**: Persist the proposal (groups + per-card entries + resolutions) in its own
tables, written by the analysis service after the gateway call, with a FK to the run.
The run artifact keeps the raw model output for audit; the UI and the apply flow read
the structured proposal, never re-parse artifact text.

**Rationale**: Apply needs per-entry state (pending/accepted/rejected/skipped) and
supersession needs "the one applicable proposal per project" — both are relational
constraints, impossible to enforce on a text artifact. 015 set the same precedent
(SpecKitContext tables beside run artifacts).

**Alternatives considered**: parse the artifact at apply-time (fragile: a model output
format change silently breaks apply; no place to store resolutions); store entries as
JSON on one row (cannot express the per-entry resolution updates or FK to cards).

## Decision 2: One gateway call per analysis, model-output as strict JSON

**Decision**: The analysis builds one prompt covering all cards (id, title, description,
linked-idea summary, comment digest) and requests a strict JSON response: an array of
`{card_id, group, justification}` with `group` limited to the three default names. The
service validates the JSON against the card set: any missing/unknown card or malformed
entry fails the run (FR-004) — no partial proposal.

**Rationale**: 012's execute_step is synchronous with a 30s HTTP timeout per call;
per-card calls (N round-trips) would multiply latency and cost and break SC-001 at 50
cards. One call bounds cost and makes "every card classified" an all-or-nothing
validation. Malformed output is a failed run, mirroring 011's ProviderCallFailed
handling.

**Alternatives considered**: one call per card (cost/latency, partial-failure limbo);
free-text output parsed heuristically (violates FR-004's testability).

## Decision 3: Board size cap of 120 cards per analysis

**Decision**: Reject a trigger when the board has more than 120 cards, with a distinct
`board_too_large` outcome (FR edge case). The cap is a named constant in the analysis
service.

**Rationale**: Keeps the single-call prompt within conservative context budgets across
the four supported providers (worst-case ~200 tokens/card input + justification output).
SC-001 commits to 50 cards; 120 leaves generous headroom without gambling on provider
limits. A future phase can shard; this feature reports the limit honestly rather than
silently truncating.

**Alternatives considered**: silent truncation (violates the edge case's contract);
sharded multi-call analysis (complexity that no current board needs — largest seeded
boards are <40 cards).

## Decision 4: Apply is one service call that replays 028's domain operations

**Decision**: `apply_proposal` iterates accepted entries inside one transaction:
create-or-reuse lane by case-insensitive name (FR-011) via 028's create_lane, then
assign via 028's assign_card_lane, with the applying user as actor. Deleted cards are
marked `skipped` and reported (FR-012). The 013 policy check runs once for the apply
action (INTERNAL_WRITE) before any write; `blocked_pending_approval` stores nothing.

**Rationale**: FR-009 requires "same domain operations as manual" — calling the 028
application services is that requirement, literally. One policy check per apply (not
per card) matches how a human batch action reads to an approver and how 013's request
maps to a reviewable summary.

**Alternatives considered**: per-card policy checks (approval spam, no clearer audit);
direct repository writes bypassing 028 services (duplicates invariants like the
lane_has_cards guard and fractional ranks).

## Decision 5: Supersession is a nullable "current" pointer, enforced in the service

**Decision**: `brainstorm_analyses.status` ∈ {running, proposed, applied, dismissed,
superseded, failed}; completing a new analysis flips any prior `proposed` row to
`superseded` in the same transaction (FR-019). A partial unique index on
`(project_id) WHERE status IN ('running','proposed')` enforces at-most-one
applicable/in-flight analysis per project (FR-020 rides the same index: an INSERT while
one is `running` violates it).

**Rationale**: The invariant lives in the schema, not in best-effort application code —
concurrent triggers race, and the index turns the race into a clean busy error.

**Alternatives considered**: advisory lock (works but leaves no queryable state);
`current_analysis_id` on the canvas row (moves brainstorm's schema for 029's concern).

## Decision 6: Justification discoverability rides activity history, not a new surface

**Decision**: Applying an entry records an activity event on the linked Idea (when one
exists) with the justification text and run id, via 006's existing activity mechanism;
free-form cards keep justification reachable through the proposal detail (FR-013).

**Rationale**: 006 already renders idea activity in both web and mobile; adding a new
per-card justification store would duplicate an audit trail that already exists.

**Alternatives considered**: justification column on brainstorm_cards (stale after
re-runs; loses run linkage).
