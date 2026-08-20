# Research — Idea Specification (030)

## Decision 1: The specification lives in the ideas module, sectioned, one table

**Decision**: `idea_specifications` in the ideas module: one row per version, sections
as a JSONB map of the nine fixed section keys to markdown strings. No per-section rows.

**Rationale**: The section set is fixed by FR-004 and edited as a document; per-section
rows buy nothing but joins. JSONB keeps section edits atomic and the validation
("every key present and non-empty") trivial. The Specification is the Idea's planning
artifact — 006's module owns the Idea lifecycle it transitions.

**Alternatives considered**: new top-level module (overkill for one aggregate); rows per
section (versioning matrix explosion); reuse 015's SpecKitContext (that is a
project-level export snapshot with different lifecycle and no sections).

## Decision 2: Draft generation mirrors 029's single-call, all-or-nothing validation

**Decision**: One gateway call via the Project Planner; the prompt demands strict JSON
`{section_key: markdown}` for exactly the nine keys; missing/extra/empty keys fail the
run (InvalidModelOutput pattern). Same busy discipline: one in-flight draft per Idea,
enforced by a partial unique index on `(idea_id) WHERE status = 'generating'`.

**Rationale**: Proven in 029; keeps SC-001 latency and prevents partial documents.

## Decision 3: Approval reuses 013 exactly as 029's apply does

**Decision**: `approve_specification` runs one `check_policy(INTERNAL_WRITE)` before
any write; blocked stores `approval_request_id` on the version and changes nothing;
approved re-drive follows the poll-on-read pattern (015/016/029). On success, in one
transaction: current version (if any) → `superseded`, draft → `current`, Idea →
`PLANNED` via 006's transition service (which records the actor and activity).

**Rationale**: Fourth consumer of the same pattern; no new approval machinery.

## Decision 4: Edits are draft-only, section-scoped, last-write-wins

**Decision**: PATCH replaces one section's markdown on a `draft` version; `current`/
`superseded` versions reject edits (FR-009). Concurrency: last-write-wins, `updated_at`
returned for the client to detect staleness. No new run, no version bump on edit.

**Rationale**: Matches FR-006 and the edge case's explicit "no merge editor" scope.

## Decision 5: Idea transition APPROVED→PLANNED goes through 006's state machine

**Decision**: The approval service calls 006's `transition_idea` (actor = approving
user) rather than writing state directly; if 006's guards reject (idea no longer
APPROVED), the whole approval fails and nothing is superseded.

**Rationale**: FR-008's attribution and the archived/rejected edge case fall out of the
existing state machine instead of a second implementation.
