# Feature Specification: SpecKit Product Integration

**Feature Branch**: `015-speckit-product-integration`

**Created**: 2026-08-14

**Status**: Draft

## Clarifications

### Session 2026-08-14

- Q: This feature doesn't fit any existing `ARCHITECTURE.md` module cleanly (not `agents` — it's artifact export, not agent runs; not `integrations` — that's for external vendor connectors, this has no external call). Where should it live? → A: New `speckit` module, `ARCHITECTURE.md` updated accordingly (human-confirmed via AskUserQuestion). This is the second module-boundary decision this session (after 014's decision to extend rather than create) — the two are consistent: 014 extended an existing module because its capability was a natural extension of 012's existing scope; 015 gets a new module because its capability (spec-ready context building, versioned export) is genuinely distinct from every existing module's purpose.

**Input**: User description: "Allow Agenith to prepare and export human-approved project
context/artifacts suitable for external SpecKit workflows. Sources: PRD §18 (SpecKit integration —
SpecKit is both the methodology used to build Agenith AND a product integration; Web Agenith does
not execute Claude Code in the initial release, it can prepare/validate specifications and export
artifacts; /speckit.tasks and implementation execution are initiated by the developer in their own
environment), Constitution II (humans own decisions), III (human-in-the-loop), XX (documentation
evolves with the system). In scope: spec-ready context builder, export idea/decision/architecture
context, draft specification assistance, artifacts/templates compatible with external SpecKit use,
version/export history, human approval before final export, clear boundary that Agenith does not
execute the developer Claude Code environment. Out of scope: running Claude Code remotely, calling
/speckit.tasks autonomously, autonomous implementation. Dependencies: 006-ideas, 007-boards-tasks,
012-agents-skills-runs, 013-approval-engine, 014-project-memory (per
specs/FEATURE-DEPENDENCIES.yaml's full design_dependencies list; all prepared this session,
provisional pending human review). New `speckit` backend module (human-confirmed via
AskUserQuestion, since no existing module fit). Draft specification assistance reuses 012's agent-
run infrastructure at GENERATE risk class (no new risk class, no change to 012's existing
READ/GENERATE-only boundary). Final export reuses 013's approval engine as its first real caller —
export is classified INTERNAL_WRITE (it durably creates a versioned artifact within Agenith) and
resolves through 013's `check_policy()`, the same generic function any feature can call; this is
the natural, expected use of already-built machinery, not a new architectural decision."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Authorized member builds spec-ready context from approved project state (Priority: P1)

An authorized Project member selects approved Ideas (006), Boards/Tasks (007) content, and other
project decisions to include, and the system assembles a structured "spec-ready context" — a
human-reviewable draft of what would become an exported artifact.

**Why this priority**: Nothing else in this feature has meaning without a context first being
assembled — draft assistance, export, and version history all operate on this foundation.

**Independent Test**: Can be fully tested by an authorized member selecting a set of Ideas/Tasks and
confirming the system assembles a structured context reflecting exactly the approved state of that
selection, excluding anything not yet approved.

**Acceptance Scenarios**:

1. **Given** an authorized Project member, **When** they select approved Ideas (006, state
   APPROVED or later per 006's lifecycle) and Board/Task content (007) to include, **Then** the
   system assembles a structured context artifact reflecting exactly that selection's current
   approved state.
2. **Given** an Idea still in DRAFT/PROPOSED/IN_REVIEW state, **When** a member attempts to include
   it in the context, **Then** the system excludes it — only approved project state is eligible
   for export (backlog acceptance baseline "export reflects approved project state").
3. **Given** an assembled context, **When** the underlying Idea/Task data later changes, **Then**
   the previously assembled context is unaffected (it is a point-in-time snapshot, not a live
   view) — this preserves the versioning guarantee (Story 4).

---

### User Story 2 - Authorized member requests AI drafting assistance on the context (Priority: P2)

An authorized member requests an agent (012, e.g., Specification Reviewer or Documentation Agent)
to help draft or refine narrative sections of the spec-ready context (e.g., summarizing an Idea's
rationale into spec-appropriate prose); the assistance is advisory, requiring the member to review
and explicitly accept changes.

**Why this priority**: Second priority — drafting assistance improves quality but is not required
for the feature's core value; a member can assemble and export context using only their own writing
(Story 1) without ever invoking an agent.

**Independent Test**: Can be fully tested by requesting drafting assistance on an assembled context,
confirming the agent's output is presented as a suggestion requiring explicit acceptance, never
silently applied.

**Acceptance Scenarios**:

1. **Given** an assembled context, **When** a member requests drafting assistance, **Then** an agent
   run (012) executes at GENERATE risk class, producing suggested text as an artifact.
2. **Given** the agent's suggested text, **When** displayed, **Then** it requires the member's
   explicit acceptance before becoming part of the context — never automatically merged (Constitution
   II/III, backlog acceptance baseline "AI may assist writing but does not independently define
   project tasks").
3. **Given** suggested text the member declines, **When** declined, **Then** the context remains
   unchanged from before the request.

---

### User Story 3 - Authorized approver approves and finalizes an export (Priority: P1)

Before a spec-ready context becomes a final, downloadable export artifact, an authorized approver
reviews and approves it via 013's approval engine; only after approval does the system produce the
final versioned export.

**Why this priority**: Equal priority to Story 1 — an export mechanism with no human gate before
finalization would violate the backlog's core acceptance baseline ("human approval before final
export") and Constitution III; this is not optional polish, it is the feature's central safety
property.

**Independent Test**: Can be fully tested by submitting an assembled context for export, confirming
it is blocked pending approval (013's HUMAN_REQUIRED/INTERNAL_WRITE resolution), approving it, and
confirming the final export artifact is then produced.

**Acceptance Scenarios**:

1. **Given** an assembled context ready for export, **When** a member requests final export,
   **Then** the system consults 013's `check_policy()` for the INTERNAL_WRITE risk class — under
   this feature's expected default (HUMAN_REQUIRED, per 013's FR-004 fail-closed default for
   INTERNAL_WRITE), an `ApprovalRequest` is created and the export is blocked pending decision.
2. **Given** a pending export approval request, **When** an eligible approver (013's existing
   PROJECT_MANAGER/`approver`-flag resolution) approves it, **Then** the system produces the final
   versioned export artifact.
3. **Given** a pending export approval request, **When** rejected, **Then** no export artifact is
   produced, and the assembled context remains available for revision and resubmission.
4. **Given** a finalized export, **When** inspected, **Then** it is traceable to the approval
   decision that authorized it (Constitution XII, consistent with 013's own auditability guarantee).

---

### User Story 4 - Authorized member reviews export version history (Priority: P3)

An authorized Project member views the history of previously finalized exports for their Project,
each reproducible and distinguishable from the others.

**Why this priority**: Lowest priority — version history is valuable for traceability but the
feature's core export capability (Stories 1-3) is complete without a browsable history; a single
successful export already satisfies the primary use case.

**Independent Test**: Can be fully tested by producing two finalized exports over time and
confirming both remain separately retrievable, each reflecting the context/approval state at the
time it was finalized.

**Acceptance Scenarios**:

1. **Given** multiple finalized exports for a Project over time, **When** a member views export
   history, **Then** each is listed with its creation time, approving decision reference, and
   content — distinguishable from every other export (backlog acceptance baseline "artifacts are
   reproducible/versioned").
2. **Given** a specific historical export, **When** retrieved, **Then** its content is byte-
   identical to what was originally finalized — never regenerated or altered after the fact.

---

### Edge Cases

- What happens when a member attempts to export a context containing zero approved Ideas/Tasks (an
  empty selection)? The system MUST allow assembling an empty or minimal context (no hard minimum
  content requirement is stated by any source), but export still requires approval like any other
  context — emptiness does not bypass Story 3's gate.
- What happens when the agent-assistance request (Story 2) fails or the underlying gateway (011) is
  unavailable? The context remains in its prior state — a failed drafting-assistance request MUST
  NOT block or corrupt the member's ability to still submit the context for export using
  member-authored content alone.
- What happens when an approved export request (Story 3) is approved, but the underlying context was
  concurrently modified between request-creation and approval? The system MUST export exactly the
  context snapshot that existed when the export was requested (User Story 1 scenario 3's
  point-in-time guarantee) — not a possibly-changed later state, so the approver's decision is
  guaranteed to match what gets exported.
- What happens when a user without Project access attempts to view export history or a specific
  export artifact? The system MUST deny access, non-enumerating, consistent with 002-014.
- What happens if a member attempts to request more draft assistance or accept another suggestion on
  a context that has already been submitted for export (FR-007)? The system MUST reject further
  amendment once export has been requested — a context is only mutable during its pre-export
  composition phase (FR-003's clarification); after submission, only the export approval outcome
  (Story 3) determines what happens next, never further content changes to that same context.
- What happens if this feature's export format needs to represent content SpecKit itself doesn't
  have a template for? Out of scope — this feature produces "artifacts/templates compatible with
  external SpecKit use" per the backlog's own phrasing; ensuring 100% fidelity to every possible
  external SpecKit template variant is the responsibility of whoever consumes the export, not a
  requirement this feature must fully anticipate.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow an authorized Project member to select approved Ideas (006) and
  Board/Task (007) content to assemble into a structured spec-ready context.
- **FR-002**: Only Idea/Task content in an approved state (per 006/007's own lifecycle definitions)
  MUST be eligible for inclusion — the system MUST exclude non-approved content from selection
  (User Story 1 scenario 2, backlog acceptance baseline).
- **FR-003**: An assembled context's included Idea/Task content MUST be a point-in-time snapshot —
  subsequent changes to the underlying Idea/Task data in 006/007 MUST NOT retroactively alter an
  already-assembled context (User Story 1 scenario 3, Edge Cases). This governs the snapshot's
  source-data independence specifically; it does NOT prohibit the context itself from being composed
  incrementally before export — accepting a draft suggestion (FR-005) explicitly amends the context's
  own content as part of assembling it, which is a distinct, still-mutable pre-export composition
  step, not a retroactive change to the Idea/Task snapshot data FR-003 protects. Once a context is
  submitted for export (FR-007), it MUST NOT be further amended — the snapshot passed to
  `check_policy()` is what gets exported (FR-009).
- **FR-004**: The system MUST allow an authorized member to request agent-drafting assistance (012,
  GENERATE risk class only — no change to 012's existing risk-class boundary) on a context's
  narrative content.
- **FR-005**: Agent-suggested content MUST be presented as a proposal requiring the member's
  explicit acceptance before becoming part of the context — never automatically merged (Constitution
  II/III, User Story 2 scenario 2).
- **FR-006**: A failed or unavailable drafting-assistance request MUST NOT block or corrupt the
  member's ability to submit the context for export using member-authored content alone (Edge
  Cases).
- **FR-007**: Requesting final export MUST consult 013's `check_policy()` function for the
  INTERNAL_WRITE risk class before producing any final export artifact — this feature MUST NOT
  bypass or duplicate 013's policy resolution with its own separate gate.
- **FR-008**: When policy resolution blocks the export pending approval, the system MUST create an
  `ApprovalRequest` (via 013) and MUST NOT produce a final export artifact until that request
  reaches `approved` (User Story 3 scenario 1, backlog acceptance baseline "human approval before
  final export").
- **FR-009**: Upon export approval, the system MUST produce a final export artifact from the exact
  context snapshot that existed at export-request time, not a possibly-changed later state (Edge
  Cases, User Story 3 scenario 2).
- **FR-010**: Upon export rejection, the system MUST NOT produce any export artifact, and the
  assembled context MUST remain available for revision and resubmission (User Story 3 scenario 3).
- **FR-011**: Every finalized export MUST be traceable to the approval decision that authorized it
  (Constitution XII, User Story 3 scenario 4).
- **FR-012**: The system MUST retain a version history of finalized exports per Project, each
  distinguishable by creation time and approval reference (User Story 4 scenario 1, backlog
  acceptance baseline "artifacts are reproducible/versioned").
- **FR-013**: A historical export's content MUST remain byte-identical to what was originally
  finalized — never regenerated, recalculated, or altered after the fact (User Story 4 scenario 2).
- **FR-014**: The system MUST NOT provide any mechanism to execute Claude Code, call
  `/speckit.tasks`, or perform autonomous implementation — this feature's entire capability
  surface stops at producing a reviewable/exportable artifact (Constitution II, backlog explicit
  non-goals, PRD §18's stated boundary).
- **FR-015**: The system MUST NOT reveal a context, export, or export history item's existence or
  content to a user without valid Project access, consistent with the non-enumeration discipline
  established in 002-014.

### Key Entities

- **SpecKitContext**: Belongs to exactly one Project. A point-in-time snapshot (FR-003) referencing
  the specific Idea/Task records included, their content as of assembly time (denormalized copy, not
  a live join, to satisfy the snapshot guarantee). Has an assembled-by actor and timestamp.
- **SpecKitDraftSuggestion**: References a `SpecKitContext` and a 012 `AgentRun`/`Step` (denormalized,
  not a hard FK, per 011/014's established decoupling precedent). Has suggested content and an
  accepted/declined state (FR-005).
- **SpecKitExport**: References the `SpecKitContext` snapshot it was produced from, and the 013
  `ApprovalRequest` that authorized it (FR-011). Immutable content once created (FR-013). Has a
  version identifier/timestamp for history ordering (FR-012).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Zero non-approved Idea/Task content appears in any assembled context, verified by a
  representative negative-path test suite (FR-002, SC mirrors backlog's "export reflects approved
  project state").
- **SC-002**: 100% of final exports are preceded by a resolved 013 `ApprovalRequest` in `approved`
  state, verified by the complete absence of any export-creation code path that bypasses
  `check_policy()` (FR-007, FR-008) — a structural guarantee, not merely a passing test.
- **SC-003**: 100% of agent-suggested draft content requires explicit member acceptance before
  affecting a context, verified by a representative test suite (FR-005).
- **SC-004**: 100% of historical exports remain byte-identical to their original finalized content
  across repeated retrieval, verified by a representative test suite (FR-013).
- **SC-005**: Zero code paths in this feature invoke Claude Code execution, `/speckit.tasks`, or any
  autonomous implementation action, verified by the complete absence of such integration points in
  the module (FR-014).

## Assumptions

- This feature lives in a new `speckit` backend module (human-confirmed via AskUserQuestion,
  `ARCHITECTURE.md` updated) — distinct from `agents` (012, which it calls for drafting assistance)
  and `integrations` (016, reserved for external vendor connectors; this feature has no external
  network call of its own).
- Export is classified INTERNAL_WRITE for 013's policy resolution — it durably creates a new
  artifact within Agenith's own system (not an external-facing write, which would be
  EXTERNAL_WRITE) — a plan-level classification choice consistent with 013's risk-class definitions,
  not requiring its own new human decision since 013 already defines INTERNAL_WRITE's fail-closed
  default (HUMAN_REQUIRED) as directly applicable here.
- "Artifacts/templates compatible with external SpecKit use" (backlog) means this feature produces
  structured content (e.g., Markdown following SpecKit's spec/plan document shape) — this feature
  does not need to achieve perfect fidelity with every possible external SpecKit template variant
  (Edge Cases); reasonable structural compatibility is sufficient.
- This feature builds on 006/007/012/013/014's patterns as provisional dependencies (all prepared
  this session pending human review) — if human review of any materially changes Idea/Task approval
  semantics, the agent-run model, or the approval engine's policy resolution, this feature requires
  revalidation.
- "Authorized approver" for export (Story 3) reuses 013's existing eligible-approver resolution
  (PROJECT_MANAGER + `approver`-flagged members, with the same Workspace/Organization escalation for
  the self-approval-deadlock case) as-is — no new approver concept is introduced.
