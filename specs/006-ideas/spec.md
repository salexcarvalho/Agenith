# Feature Specification: Ideas

**Feature Branch**: `006-ideas`

**Created**: 2026-08-13

**Status**: Draft

**Input**: User description: "Implement the human-owned idea lifecycle, collaboration and
AI-validation-ready data model without autonomous task creation. Sources: PRD §10 (Ideas — lifecycle
DRAFT→PROPOSED→IN_REVIEW→APPROVED→PLANNED→IN_EXECUTION→DONE, alternate terminals
REJECTED/ARCHIVED; 'Ideas are distinct from Tasks'; AI may validate/suggest/ask questions/help
prepare a decision record but may NOT silently create a task set), §14 (Approval engine — full
autonomy-level/risk-class policy engine is a later feature, 013; this feature only records
Idea-lifecycle decision metadata, not the general policy engine), Constitution I (Spec-driven), II
(Humans own project decisions), III (Human-in-the-loop), IV (Tenant/project isolation), XII
(Auditability). In scope: Idea CRUD within a Project, the 8-state lifecycle, comments and activity
history, tags/labels and authorship, approval metadata and rationale (decision record fields, not
the policy engine), fields/hooks for later AI validation attachment. Out of scope: autonomous task
generation, spatial brainstorm canvas (009), AI provider calls (010/011), the general approval
autonomy-level policy engine (013). Dependencies 003-organization-workspace-project,
004-rbac-membership-invitations, 005-i18n-theme-design-system — all prepared this session via
/prepare-features, provisional pending human review."

## Clarifications

### Session 2026-08-13

- Q: Should moving an Idea from PLANNED to IN_EXECUTION require it to actually be linked to a real
  Board/Task (which doesn't exist until feature 007), or is IN_EXECUTION just a state label with no
  enforced link in this feature? → A: Pure lifecycle state label, no enforced Board/Task link in
  this feature — matches `specs/FEATURE-DEPENDENCIES.yaml`'s established direction (007 depends on
  006's design, not the reverse); 007 later adds the connection as an additive relationship.
- Q: Should comments on an Idea support threaded replies, or is the comment list flat chronological?
  → A: Flat chronological, no threading — matches User Story 3's single-timeline acceptance
  scenarios; a nullable parent-comment reference can be added additively later if ever needed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Project member creates and develops an idea (Priority: P1)

A Project member with sufficient standing creates an Idea within a Project — a title, description,
and optional tags — starting in DRAFT state, and can edit it while it remains theirs to shape before
proposing it for review.

**Why this priority**: This is the entry point of the entire feature; nothing else (comments,
lifecycle transitions, AI-validation fields) has meaning without an Idea existing first.

**Independent Test**: Can be fully tested by a Project member creating an Idea with a title and
description, confirming it exists in DRAFT state, is attributed to them as author, and is editable
by them.

**Acceptance Scenarios**:

1. **Given** a Project the user is a member of, **When** they create an Idea with a title and
   description, **Then** the Idea is created in DRAFT state, attributed to them as author, with
   creation/update timestamps recorded.
2. **Given** an Idea in DRAFT state authored by the user, **When** they edit its title, description,
   or tags, **Then** the changes are persisted and reflected immediately.
3. **Given** an Idea title that is empty or exceeds a reasonable maximum length, **When** a user
   attempts to create or update it, **Then** the system rejects the request and explains the
   violated rule.
4. **Given** a user with no membership in a Project, **When** they attempt to create an Idea within
   it, **Then** the system denies the action.

---

### User Story 2 - Idea moves through its lifecycle with human decisions at each transition (Priority: P1)

An authorized Project member moves an Idea through its lifecycle states
(DRAFT→PROPOSED→IN_REVIEW→APPROVED→PLANNED→IN_EXECUTION→DONE), or to a terminal
REJECTED/ARCHIVED state, with each transition recorded — who made the decision, when, and why —
and no transition ever happens automatically or without an identifiable human actor.

**Why this priority**: Equal priority to Story 1 — the lifecycle itself, and its human-owned
transitions, is the core product value this feature exists to deliver (Constitution II/III); an
Idea that can only be created but never progress has no product value.

**Independent Test**: Can be fully tested by moving a single Idea through several consecutive valid
transitions, confirming each is attributed to an identifiable actor with a timestamp, and that an
invalid or out-of-order transition is rejected.

**Acceptance Scenarios**:

1. **Given** an Idea in DRAFT state, **When** its author moves it to PROPOSED, **Then** the
   transition succeeds and is recorded with actor and timestamp.
2. **Given** an Idea in IN_REVIEW state, **When** an authorized reviewer moves it to APPROVED,
   **Then** the transition succeeds, and the system captures a rationale field for the decision
   (may be empty, but the field exists and is persisted when provided).
3. **Given** an Idea in IN_REVIEW state, **When** an authorized reviewer instead rejects it,
   **Then** the Idea moves to REJECTED (a terminal state) with the same actor/timestamp/rationale
   capture as an approval.
4. **Given** an Idea in any non-terminal state, **When** an authorized member archives it,
   **Then** the Idea moves to ARCHIVED (a terminal state), preserving its history rather than
   deleting it.
5. **Given** an Idea in DRAFT state, **When** someone attempts to move it directly to APPROVED
   (skipping PROPOSED/IN_REVIEW), **Then** the system rejects the invalid transition and explains
   which states are reachable from DRAFT.
6. **Given** an Idea already in a terminal state (REJECTED, ARCHIVED, or DONE), **When** anyone
   attempts any further lifecycle transition, **Then** the system rejects it — terminal states do
   not resume.
7. **Given** any lifecycle transition, **When** it completes, **Then** no system process — AI or
   otherwise — performs it without an identifiable human actor; the system provides no mechanism
   for autonomous, unattended lifecycle progression.

---

### User Story 3 - Team collaborates on an idea via comments and sees its history (Priority: P2)

Project members discuss an Idea through comments, and anyone with access can see a chronological
activity history of the Idea's comments and lifecycle transitions, preserving the collaborative
context behind how a decision was reached.

**Why this priority**: Second priority — collaboration and history matter once Ideas exist and move
through their lifecycle (Stories 1-2), but the feature has value without them for a single
author working alone; comments/history add the team-context layer.

**Independent Test**: Can be fully tested by two Project members exchanging comments on an Idea and
a third viewing the resulting activity history, confirming all comments and lifecycle transitions
appear in chronological order with correct authorship.

**Acceptance Scenarios**:

1. **Given** an Idea a user has access to, **When** they add a comment, **Then** it is persisted
   with author and timestamp and visible to other members with access to that Idea.
2. **Given** an Idea with prior comments and lifecycle transitions, **When** a member views its
   activity history, **Then** they see a single chronological timeline combining both comments and
   lifecycle transitions, not two disconnected views.
3. **Given** a user with no access to the Idea's Project, **When** they attempt to read its comments
   or history, **Then** the system denies access, consistent with the tenant-isolation and
   non-enumeration discipline established in 003/004.
4. **Given** a comment already posted, **When** its author edits or deletes it, **Then** the change
   is reflected but the activity history retains a record that an edit/deletion occurred (not a
   silent rewrite of history).

---

### User Story 4 - Idea data model supports later AI validation without redesign (Priority: P3)

The Idea data model includes the fields/hooks a later AI-validation feature (010+) will need to
attach validation results (clarity feedback, missing-information flags, contradiction/risk
identification, suggested title/description) to an Idea, without requiring a schema redesign when
that feature ships.

**Why this priority**: Lowest priority because it has no user-facing behavior in this feature by
itself — no AI provider call happens here (explicitly out of scope) — it exists purely to avoid
costly rework later, so it is validated by data-model review, not by a user journey.

**Independent Test**: Can be fully tested by confirming the data model has a place to attach a
future AI-validation artifact to a specific Idea (and optionally a specific version/state of it)
without requiring new foreign keys on the core Idea table itself.

**Acceptance Scenarios**:

1. **Given** the Idea data model, **When** reviewed for AI-validation extensibility, **Then** it
   includes an attachment point (e.g., a related entity) capable of holding future validation
   results without altering the core Idea table's schema.
2. **Given** this feature ships with no AI provider integration, **When** the system is used,
   **Then** no AI validation is invoked, requested, or fabricated — the hooks exist structurally but
   are inert until a later feature activates them.

---

### Edge Cases

- What happens when an Idea's author is removed from the Project (004's revoke mechanism) while
  the Idea is still in a non-terminal state? The Idea and its history are retained; authorship
  attribution is preserved (historical fact), but the removed user can no longer act on it — an
  authorized remaining Project member may continue moving it through its lifecycle.
- What happens when two members attempt conflicting lifecycle transitions on the same Idea at
  nearly the same time (e.g., one approves while another rejects)? The system MUST apply
  transitions atomically — the first to be processed succeeds, the second MUST be evaluated against
  the Idea's resulting state and rejected if no longer valid from that state (no lost-update race
  where both silently apply).
- What happens when an Idea has zero comments and zero lifecycle transitions beyond creation (a
  freshly created DRAFT idea)? The activity history shows exactly one entry — its creation — not an
  empty or broken view.
- What happens when someone attempts to comment on an ARCHIVED or DONE Idea? Comments remain
  allowed on terminal-state Ideas (preserving the ability to discuss completed/archived work) —
  only lifecycle *transitions* are blocked on terminal states, not collaboration.
- What happens when tags/labels are applied inconsistently (e.g., near-duplicate free-text tags)?
  This feature treats tags as simple free-text labels with no controlled vocabulary or
  normalization requirement — deduplication/taxonomy management is not required in this feature's
  scope.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow an authorized Project member to create an Idea within a Project,
  with a title, a description, and optional tags, starting in DRAFT state.
- **FR-002**: The system MUST record the authoring user and creation/last-modified timestamps for
  every Idea (Constitution XII).
- **FR-003**: The system MUST allow an Idea's author (or another authorized Project member) to edit
  its title, description, and tags while it remains in a non-terminal state.
- **FR-004**: The system MUST enforce exactly this lifecycle transition graph, rejecting any
  transition not listed here as valid from the Idea's current state (US2 acceptance scenario 5):
  - `DRAFT → PROPOSED`
  - `PROPOSED → IN_REVIEW`
  - `IN_REVIEW → APPROVED`
  - `IN_REVIEW → REJECTED` (a review decision to not proceed)
  - `APPROVED → PLANNED`
  - `APPROVED → REJECTED` (a later reversal, before planning/execution starts)
  - `PLANNED → IN_EXECUTION`
  - `IN_EXECUTION → DONE`
  - any non-terminal state → `ARCHIVED` (FR-006)

  No other transition is valid — in particular, `REJECTED` is reachable only from `IN_REVIEW` or
  `APPROVED`, never from `DRAFT`/`PROPOSED`/`PLANNED`/`IN_EXECUTION` directly, and no state may be
  skipped in the primary DRAFT→...→DONE sequence.
- **FR-005**: REJECTED, ARCHIVED, and DONE MUST be treated as terminal — the system MUST reject any
  further lifecycle transition attempted from a terminal state.
- **FR-006**: ARCHIVED MUST be reachable from any non-terminal state (an Idea can be archived at any
  point in its active life, not only from specific states), preserving its data rather than deleting
  it.
- **FR-007**: Every lifecycle transition MUST be performed by an identifiable, authorized human
  actor and MUST be recorded with that actor's identity, a timestamp, and an optional rationale
  field — the system MUST provide no mechanism for a lifecycle transition to occur without an
  identifiable human actor (Constitution II, III).
- **FR-008**: The system MUST enforce, server-side, that only a Project member with sufficient
  standing may create, edit, or transition an Idea within that Project — authorization is never
  inferred from client input (Constitution IV, reusing 004's capability-check pattern).
- **FR-009**: The system MUST allow Project members with access to add, edit, and delete comments on
  an Idea, in any state including terminal states (Edge Cases). Comments are a flat chronological
  list — no threaded replies in this feature's scope (Clarifications).
- **FR-010**: The system MUST provide a single chronological activity history per Idea, combining
  comments and lifecycle transitions into one timeline, including at minimum the Idea's own creation
  as the first entry.
- **FR-011**: An edited or deleted comment MUST leave a record in the activity history that an edit
  or deletion occurred, rather than silently rewriting history (Edge Cases, Constitution XII).
- **FR-012**: Concurrent conflicting lifecycle-transition attempts on the same Idea MUST be resolved
  atomically — at most one transition from a given state succeeds; a second attempt evaluated
  against the now-changed state MUST be rejected if no longer valid (Edge Cases).
- **FR-013**: The system MUST NOT provide any mechanism for autonomous or AI-initiated creation of
  Tasks or task sets from an Idea in this feature's scope (Constitution II, backlog non-goal).
- **FR-014**: The system MUST NOT integrate with or call any AI provider in this feature's scope —
  AI-validation fields exist structurally (FR-015) but remain inert until a later feature activates
  them.
- **FR-015**: The Idea data model MUST include an extensibility point (a related entity, not new
  columns on the core Idea table) capable of holding a future AI-validation artifact
  (clarity/missing-information/contradiction-risk feedback, suggested title/description) attached to
  a specific Idea, without requiring a schema redesign when AI validation is later activated (010+).
- **FR-016**: Idea-lifecycle decision metadata (actor, timestamp, rationale — FR-007) is scoped to
  this feature's own record-keeping needs; this feature MUST NOT implement the general
  autonomy-level/risk-class approval policy engine described in PRD §14 (that is 013's scope) —
  Idea decisions in this feature are always human-performed, so no autonomy-level policy is needed
  here.
- **FR-017**: The system MUST NOT reveal the existence of an Idea, its comments, or its history to a
  user without valid Project access, consistent with the non-enumeration discipline established in
  002/003/004.
- **FR-018**: When an Idea's author's Project membership is later revoked, the system MUST retain
  the Idea, its authorship attribution, and its full history unchanged (Edge Cases) — revocation
  affects the former member's ability to act, not the historical record.

### Key Entities

- **Idea**: Belongs to exactly one Project. Has a title, description, tags (free-text list), a
  lifecycle `state` (one of the 8 defined states), author, creation/update timestamps.
- **IdeaTransition**: Records one lifecycle state change for an Idea — from-state, to-state, actor,
  timestamp, optional rationale (FR-007). Append-only, never edited/deleted.
- **IdeaComment**: A comment on an Idea — author, body, creation timestamp, optional edited/deleted
  marker (FR-011) preserving the fact of the edit/deletion in history without necessarily retaining
  deleted content indefinitely (content-retention specifics are a plan-level detail, not a product
  decision — see Assumptions).
- **IdeaValidationArtifact** (extensibility point, FR-015): A related entity capable of holding a
  future AI-validation result for a specific Idea; created and populated by a later feature (010+),
  not this one — this feature only establishes the entity/relationship shape.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of Idea lifecycle transitions have an identifiable human actor, timestamp, and
  (when provided) rationale recorded — zero transitions occur without this, verified by a
  representative test suite.
- **SC-002**: 100% of invalid/out-of-order lifecycle transition attempts are rejected, verified by a
  representative negative-path test suite covering every non-adjacent state pair.
- **SC-003**: A user viewing an Idea's activity history sees comments and lifecycle transitions in a
  single correctly-ordered chronological timeline, 100% of observed cases.
- **SC-004**: 100% of Idea/comment/history read and write requests are authorized server-side; no
  Project-membership check exists only in client-side code.
- **SC-005**: Adding the AI-validation extensibility point (FR-015) requires zero schema changes to
  the core Idea table when verified against a later feature's design (structural review, not a
  runtime metric).

## Assumptions

- "Authorized Project member" for creation/editing follows 004's Project role capability matrix —
  this feature defines which specific roles/capabilities apply (e.g., EDITOR+ can create/edit, all
  members can comment) as a plan-level mapping onto 004's existing matrix, not a new RBAC decision,
  since 004 was explicitly designed to be extended by later features' capability needs.
- Deleted-comment content retention (soft-delete preserving content for audit vs. hard-delete
  preserving only the fact of deletion) is a plan-level implementation detail — the requirement
  (FR-011) only mandates that the *fact* of an edit/deletion is visible in history, not a specific
  retention mechanism, so this does not require human input at the specification stage.
- FR-015's `IdeaValidationArtifact` extensibility point being defined but unpopulated in this
  feature — no rows are ever created here, it is inert placeholder structure — is a reasonable
  default given the explicit AI-provider-calls non-goal.
- Tags are simple free-text with no controlled vocabulary (Edge Cases) — a taxonomy/label-management
  system is out of this feature's scope and not implied by the backlog brief.
- This feature builds on 003/004/005's data/authorization/i18n patterns as provisional dependencies
  (all three were prepared, not yet human-reviewed, in this same session) — if human review of any
  of them materially changes tenancy/RBAC/i18n shape, this feature requires revalidation.
