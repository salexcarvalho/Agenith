# Research: SpecKit Product Integration

## Decision 1: Export classified INTERNAL_WRITE, resolved via 013's existing `check_policy()`

**Decision**: `request_export.py` calls 013's `check_policy(risk_class=INTERNAL_WRITE,
scope=project, action_context={...})` exactly once per export request — no separate gating logic is
built in this feature.

**Rationale**: 013 was purpose-built as a decoupled, generically-callable function
(013's research.md Decision 2) specifically so future features would not need to reinvent
approval-gating. This feature is the first real production proof of that design. INTERNAL_WRITE
(not EXTERNAL_WRITE) is correct because the export artifact is created and stored within Agenith's
own system — it does not itself push data to an external system (that would be a different action,
out of this feature's scope per PRD §18's explicit boundary).

**Alternatives considered**: A feature-specific approval flag/gate built directly into `speckit`
(bypassing 013) — rejected as duplicating governance logic 013 already provides, and as
inconsistent with the explicit design intent documented in 013's own research.md.

## Decision 2: Snapshot via denormalized copy, not a live join

**Decision**: `snapshot.py` reads the currently-approved Idea/Task content at assembly/finalization
time and writes a full denormalized copy into `SpecKitContext`/`SpecKitExport` — no foreign key to
the live `Idea`/`Task` rows is used for content retrieval after the snapshot is taken.

**Rationale**: FR-003/FR-013 require the assembled context and finalized export be genuinely
immutable against later changes to the source data — a live join would silently reflect later
edits, violating both requirements. This mirrors 011/014's established "denormalize for
lifecycle-independence" precedent, applied here for correctness/immutability rather than for
surviving deletion.

**Alternatives considered**: Storing only references (Idea/Task ids) and joining at read time —
rejected as directly violating FR-003/FR-013's immutability requirement; a later edit to a
referenced Idea would silently alter a "finalized" export, which is precisely what these
requirements prohibit.

## Decision 3: No new module extends 012 or 013 — `speckit` calls them as external consumers

**Decision**: `speckit`'s application layer imports 012's agent-run trigger function and 013's
`check_policy()` as ordinary cross-module function calls (same pattern as any module calling
`memberships`' capability matrix) — no changes to 012 or 013's own code are needed.

**Rationale**: Proves both prior features' decoupling designs hold under real use, and keeps this
feature's own scope additive-only (Constitution XVII, backward-compatible public contracts) — no
risk of regressing 012/013's already-designed behavior.

**Alternatives considered**: N/A — this follows directly from 012/013's own stated design intent;
no alternative was seriously considered.

## Decision 4: No new dependency

**Decision**: No new backend or frontend package is introduced.

**Rationale**: Context/export content is structured text (Markdown-shaped), producible with plain
string formatting — no templating-engine dependency needed at this feature's scope (the "reasonable
structural compatibility, not perfect fidelity" bar set in spec.md's Assumptions).

**Alternatives considered**: A dedicated templating library (e.g., Jinja2) — considered but not
adopted; plain Python f-strings/format functions are sufficient for the structural Markdown output
this feature needs, and Jinja2 is not currently a dependency (avoiding an unjustified addition).
