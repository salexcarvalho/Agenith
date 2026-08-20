# Feature Specification: AI Board Analysis

**Feature Branch**: `029-ai-board-analysis`

**Created**: 2026-08-20

**Status**: Draft

**Input**: User description: "AI board analysis (Phase 2 of the brainstorm roadmap, building on 028's lanes). A Project member with brainstorm edit capability triggers an AI analysis of the whole Brainstorm board. The analysis runs as an Agent Run (012) using the Idea Analyst: it reads every card in scope and produces (1) a proposed classification of every card into proposal lanes (default triage: Viable / Needs analysis / Not viable; lane names editable before applying) and (2) a per-card written justification. The proposal is stored as run artifacts with full traceability and rendered on the brainstorm board as a reviewable proposal — the AI never moves a card. A human reviews and applies: accept everything, accept card-by-card, or dismiss; applying creates the lanes through 028's endpoints and assigns cards through the existing manual assignment, recorded as the applying user's action, and is subject to the approval engine policy check when the project's policy requires it. Re-running the analysis produces a new proposal; it never silently re-applies."

## Clarifications

### Session 2026-08-20

- Q: What happens to a pending (unapplied) proposal when a new analysis is run? → A: The
  new proposal becomes the project's single current proposal; the previous one stops
  being applicable (its run and artifacts remain inspectable as history). At most one
  applicable proposal exists per project at any time.
- Q: What happens when a member triggers an analysis while one is already running? → A:
  The trigger is rejected with a distinct "analysis already running" outcome; no second
  run starts. (Promoted from Assumptions to a testable requirement.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Analyze the board and review a classification proposal (Priority: P1)

After a brainstorm session leaves a Project's board full of unsorted cards, a member
triggers "Analyze board". The Idea Analyst reads every card — title, description, the
linked Idea's content and comments — and returns a proposal: each card classified into
one of three triage groups (default names: Viable / Needs analysis / Not viable) with a
short written justification per card. The proposal renders on the board as an overlay
the member can inspect card by card. Nothing on the board has moved.

**Why this priority**: This is the feature's entire reason to exist — turning an
unstructured pile of ideas into a reviewed, justified triage. Every other story
consumes this proposal.

**Independent Test**: On a board with several cards and no lanes, trigger an analysis
and confirm a complete proposal (every card classified, every classification justified)
is visible for review while the board's cards remain exactly where they were.

**Acceptance Scenarios**:

1. **Given** a board with cards and an enabled model in the Workspace catalog, **When**
   an authorized member triggers an analysis, **Then** an Agent Run is created and its
   resulting proposal classifies every card in scope into exactly one proposed group,
   each with a non-empty justification.
2. **Given** a completed analysis, **When** the member views the board, **Then** the
   proposal is presented for review and no card's lane assignment or position has
   changed.
3. **Given** a completed analysis, **When** the member opens the run's detail, **Then**
   the run shows the agent, model, token/cost usage and the produced artifact
   (traceability equal to any other Agent Run).
4. **Given** a Workspace with no enabled model, **When** a member triggers an analysis,
   **Then** the request is rejected with a clear "no model configured" outcome and no
   run artifact claims a classification.

---

### User Story 2 - Apply the proposal as a human decision (Priority: P2)

The reviewing member accepts the proposal — wholesale or card by card — optionally
renaming the proposed groups first. Applying creates the corresponding lanes on the
board and assigns the accepted cards to them, recorded as that member's action. Cards
whose proposed classification was dismissed stay where they are.

**Why this priority**: Without an apply step the proposal is read-only advice; this
story turns it into board structure while keeping the human as the actor of record.

**Independent Test**: With a stored proposal, accept part of it and dismiss the rest;
confirm accepted cards land in newly created lanes attributed to the applying user and
dismissed cards remain untouched.

**Acceptance Scenarios**:

1. **Given** a reviewable proposal, **When** the member accepts it in full, **Then**
   the proposed lanes exist on the board and every proposed card is assigned to its
   group's lane, with the applying member recorded as the actor.
2. **Given** a reviewable proposal, **When** the member renames a proposed group before
   applying, **Then** the created lane carries the edited name.
3. **Given** a reviewable proposal, **When** the member accepts some cards and rejects
   others, **Then** only the accepted cards move and the rejected ones keep their
   current lane (or remain unassigned).
4. **Given** a Project whose approval policy requires human approval for internal
   writes, **When** a member applies a proposal, **Then** the apply is blocked pending
   approval and proceeds only after a qualified approver decides.
5. **Given** an applied card, **When** a member views that card or its linked Idea's
   activity, **Then** the justification for its classification remains discoverable.

---

### User Story 3 - Re-run without losing history (Priority: P3)

Weeks later, after new cards were added, a member re-runs the analysis. A new proposal
is produced against the board's current state; earlier runs and their artifacts remain
inspectable, and nothing from the new proposal is applied until a human accepts it.

**Why this priority**: Boards evolve; the feature is only trustworthy if re-analysis is
safe by default and history is never overwritten.

**Independent Test**: Run an analysis, apply it, add cards, run again — confirm the
second proposal covers the new state, the first run's artifacts are still readable, and
no second-run classification was applied automatically.

**Acceptance Scenarios**:

1. **Given** a board with an already-applied analysis, **When** a member re-runs the
   analysis, **Then** a new proposal is created and nothing is applied automatically.
2. **Given** two completed runs, **When** a member lists the project's runs, **Then**
   both appear with their own artifacts and usage records.
3. **Given** a new proposal that classifies an already-laned card differently, **When**
   the member applies it, **Then** the card moves only because of that explicit apply.

---

### Edge Cases

- Empty board: triggering an analysis on a board with no cards is rejected up front
  with a clear message — no run is started and no cost is incurred.
- Concurrent edits: a card deleted between analysis and apply is skipped during apply
  and reported as skipped; the rest of the proposal still applies.
- Lane name collision: applying a proposal whose group name matches an existing lane
  assigns cards to the existing lane instead of creating a duplicate.
- Model failure mid-analysis: if the provider call fails, the run records the failure
  and no partial proposal is offered for apply.
- Oversized boards: if the board exceeds what a single analysis can read, the analysis
  reports the limit rather than silently truncating the card set.
- Authorization drift: a member who loses brainstorm edit capability between analysis
  and apply cannot apply; the proposal remains reviewable by authorized members.
- A card with no linked Idea (free-form card) is classified from its own content alone.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An authorized Project member MUST be able to trigger an analysis of a
  Project's brainstorm board; the trigger requires the same capability as editing
  brainstorm cards.
- **FR-002**: The analysis MUST execute as an Agent Run attributed to the Idea Analyst,
  with the same lifecycle, timeline, artifact and usage/cost records as any other run.
- **FR-003**: The analysis input for each card MUST include the card's title/description
  and, when the card links an Idea, that Idea's description and comments. Project
  memory content MAY be included only where an existing memory grant allows it.
- **FR-004**: The analysis output MUST classify every card in scope into exactly one of
  the proposal's groups and MUST attach a non-empty written justification per card.
- **FR-005**: The default proposal groups MUST be "Viable", "Needs analysis" and "Not
  viable", and the proposal MUST NOT be limited to these names — group names are
  editable by the reviewer before applying.
- **FR-006**: Producing a proposal MUST NOT create, rename or delete lanes, MUST NOT
  change any card's lane or position, and MUST NOT alter any Idea's lifecycle state.
- **FR-007**: The proposal MUST be presented for human review on the brainstorm board,
  showing each card's proposed group and justification.
- **FR-008**: An authorized member MUST be able to apply a proposal in full, apply it
  card-by-card, or dismiss it entirely.
- **FR-009**: Applying MUST create missing lanes and assign accepted cards through the
  same domain operations as manual lane management, recorded with the applying user as
  actor — never the agent.
- **FR-010**: Applying MUST pass the approval engine's policy check as an internal
  write; when policy requires approval, the apply MUST block until a qualified human
  decision and MUST proceed only on approval.
- **FR-011**: Applying a group whose name matches an existing lane (case-insensitive)
  MUST reuse that lane instead of creating a duplicate.
- **FR-012**: A card that no longer exists at apply time MUST be skipped and reported;
  the remainder of the apply MUST NOT be aborted by the skip.
- **FR-013**: Each applied card's justification MUST remain retrievable afterwards from
  the card or its linked Idea's activity history.
- **FR-014**: Re-running the analysis MUST create a new proposal without applying
  anything and without deleting earlier runs' artifacts.
- **FR-015**: Triggering an analysis on a board with no cards MUST be rejected before
  any run or provider call is made.
- **FR-016**: When the Workspace has no enabled model, the trigger MUST fail with a
  distinct, user-legible outcome and MUST NOT produce a proposal.
- **FR-017**: A proposal MUST only ever be applied by an authenticated member holding
  the required capability at apply time; eligibility at analysis time is not
  sufficient.
- **FR-018**: All user-facing strings introduced by this feature MUST exist in both
  `pt-BR` and `en-US`.
- **FR-019**: At most one applicable proposal MUST exist per Project: completing a new
  analysis MUST supersede any pending proposal (which becomes non-applicable history)
  while leaving every earlier run's artifacts intact.
- **FR-020**: Triggering an analysis while one is already running for the same Project
  MUST be rejected with a distinct busy outcome and MUST NOT start a second run.

### Key Entities

- **Board Analysis (proposal)**: the reviewable outcome of one analysis run — an
  ordered set of proposed groups, each holding per-card entries (card reference,
  justification). Belongs to exactly one Project and one Agent Run; has a lifecycle of
  proposed → partially/fully applied, dismissed, or superseded by a newer proposal;
  never mutates the board by itself.
- **Proposal Entry**: one card's classification within a proposal — proposed group,
  justification, and its resolution (pending / accepted / rejected / skipped).
- **Agent Run (existing)**: the run that produced the proposal; source of traceability
  (agent, model, usage, artifacts).
- **Lane (existing, 028)**: the structure a proposal materializes into when applied.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a board of up to 50 cards, a member obtains a complete reviewable
  proposal (every card classified and justified) in under 2 minutes end-to-end.
- **SC-002**: 100% of applied classifications are attributable: each names the applying
  user, the producing run, and a justification retrievable after apply.
- **SC-003**: Zero board mutations originate from the analysis itself across the test
  suite — every lane creation and card assignment traces to a human apply action.
- **SC-004**: A reviewer can rename groups and apply a 20-card proposal in under
  1 minute of interaction.
- **SC-005**: With approval policy set to require human approval, 100% of apply
  attempts are blocked until an eligible approver decides.

## Assumptions

- 028's lanes are the only materialization target; no new board structure is invented.
- 012's Agent Run + 011's gateway are reused as-is; no new agent is added to the
  catalog (the Idea Analyst gains this as its board-level use).
- The proposal's card scope is the whole board (no partial selection in this feature).
- Duplicate detection, spec generation and task generation remain out of scope
  (separate roadmap phases).
- Mobile renders no new analysis UI in this feature; the board remains readable there.
