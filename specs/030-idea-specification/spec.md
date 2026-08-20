# Feature Specification: Idea Specification

**Feature Branch**: `030-idea-specification`

**Created**: 2026-08-20

**Status**: Draft

**Input**: User description: "Transform a viable Idea into a complete, structured Specification (F1 phase 2 of the execution plan; vision §4). From an Idea's card the user asks AI to draft a specification using the idea's content, comments, the project's context and memory grants, and multi-perspective agents. The draft is a structured document — objective, scope, functional requirements, non-functional requirements, acceptance criteria, architecture notes, dependencies, risks, implementation outline — produced as an Agent Run artifact and saved as a versioned draft attached to the Idea. The human edits and approves it; approval is what makes it the Idea's current Specification and transitions the Idea to PLANNED. A Specification is the bridge between a product idea and technical work: 031 will generate Tasks from an approved Specification. AI never approves; AI never creates tasks here."

## Clarifications

### Session 2026-08-20

- Q: Does drafting require the Idea to be in a specific lifecycle state? → A: Drafting is
  allowed from `APPROVED` (the vision's "considered viable"); the spec-approval step is
  what moves the Idea to `PLANNED`. Earlier states are rejected with a legible outcome.
- Q: One specification per idea, or many? → A: One *current* specification per Idea,
  with versioned drafts behind it — approving a new draft supersedes the previous
  current version (mirrors 029's one-applicable-proposal discipline).
- Q: Who approves a specification? → A: The approval engine decides eligibility — the
  apply/approve action is an INTERNAL_WRITE policy check (013), so the project's policy
  (default fail-closed: HUMAN_REQUIRED with an eligible approver) governs it, not a new
  role.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Draft a specification from a viable idea (Priority: P1)

From an APPROVED Idea, a member asks for a specification draft. The system runs the
Project Planner agent with the idea's title/description/comments and granted project
memory; the result is a structured draft (objective, scope, FRs, NFRs, acceptance
criteria, architecture notes, dependencies, risks, implementation outline) stored as a
versioned draft on the Idea, fully traceable as an Agent Run.

**Why this priority**: The draft is the bridge artifact; nothing downstream (approval,
tasks) exists without it.

**Independent Test**: On an APPROVED idea with comments, request a draft and confirm a
structured document with every required section exists as draft v1, run-traceable, and
the Idea's state did not change.

**Acceptance Scenarios**:

1. **Given** an APPROVED Idea and an enabled model, **When** a member requests a draft,
   **Then** a draft version is created containing every required section, linked to a
   completed Agent Run with usage recorded.
2. **Given** an Idea in DRAFT or IN_REVIEW, **When** a member requests a draft, **Then**
   the request is rejected with a state-specific message and no run starts.
3. **Given** a Workspace without an enabled model, **When** a draft is requested,
   **Then** the request fails with the no-model outcome, no draft is created.
4. **Given** a completed draft, **When** the member views the Idea, **Then** the draft
   is readable section by section and marked as an unapproved draft.

---

### User Story 2 - Edit and approve the specification (Priority: P2)

The member edits any section of the draft, then submits it for approval. Approval is
policy-gated (013, INTERNAL_WRITE); once approved, the draft becomes the Idea's current
Specification, the Idea transitions APPROVED → PLANNED, and the specification becomes
read-only (a new draft is required to change it).

**Why this priority**: Human ownership of the bridge document is the product's core
principle; an unapproved draft must never feed downstream work.

**Independent Test**: Edit one section, approve under an AUTO policy, and confirm the
Idea is PLANNED with a read-only current Specification carrying the edit.

**Acceptance Scenarios**:

1. **Given** a draft, **When** the member saves section edits, **Then** the edited
   content persists as the same draft version's content (draft editing, not a new run).
2. **Given** an edited draft, **When** approval is requested and policy allows (or an
   approver approves), **Then** the draft becomes the current Specification and the
   Idea transitions to PLANNED, attributed to the approving human.
3. **Given** a policy requiring approval, **When** approval is requested, **Then** the
   action blocks pending an eligible approver's decision and nothing changes until it.
4. **Given** an approved Specification, **When** any edit is attempted on it, **Then**
   it is rejected — a new draft must be created instead.

---

### User Story 3 - Revise with a new version without losing history (Priority: P3)

Later, the member requests a new draft (fresh AI pass over the now-richer idea) or
clones the current Specification into a draft, edits and approves it. The new version
becomes current; prior versions remain readable with their run lineage.

**Why this priority**: Ideas evolve after planning; versioning keeps the bridge honest
without rewriting history.

**Acceptance Scenarios**:

1. **Given** a current Specification, **When** a new draft is requested, **Then** it is
   created as the next version, the current Specification stays current until the new
   draft is approved.
2. **Given** two approved versions, **When** the member views history, **Then** both
   are readable and the newest is marked current.

---

### Edge Cases

- Draft requested while another draft run is in flight for the same Idea → rejected as
  busy (same one-in-flight discipline as 029).
- Model output missing a required section → the run fails; no partial draft (mirrors
  029's all-or-nothing validation).
- Idea archived/rejected after a draft exists → drafts stay readable; approval of a
  draft for a non-APPROVED idea is rejected.
- Approving user loses capability between edit and approve → approval rejected at
  action time.
- Concurrent edits to the same draft → last-write-wins with updated_at surfaced; no
  merge editor in this feature.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A member with idea-edit capability MUST be able to request a
  specification draft from an Idea in `APPROVED` state; other states are rejected with
  a state-specific outcome.
- **FR-002**: Drafting MUST execute as an Agent Run (Project Planner agent) with usage
  and artifacts recorded, reusing the same model resolution as other runs.
- **FR-003**: The draft input MUST include the Idea's title/description and comments;
  project memory content MAY be included only under existing grants.
- **FR-004**: A draft MUST contain exactly these sections, each non-empty: objective,
  scope, functional requirements, non-functional requirements, acceptance criteria,
  architecture notes, dependencies, risks, implementation outline. Model output failing
  this MUST fail the run with no partial draft.
- **FR-005**: Drafts MUST be versioned per Idea (v1, v2, …); at most one draft run in
  flight per Idea.
- **FR-006**: Members MUST be able to edit any section of an unapproved draft; edits
  persist without a new run and without changing the version number.
- **FR-007**: Approving a draft MUST pass a 013 policy check (INTERNAL_WRITE); blocked
  outcomes MUST change nothing until decided.
- **FR-008**: On approval, the draft MUST become the Idea's current Specification, the
  previous current version (if any) MUST be superseded, and the Idea MUST transition to
  `PLANNED` attributed to the approving user.
- **FR-009**: An approved Specification MUST be immutable; changes require a new draft.
- **FR-010**: All versions MUST remain readable with their producing run (when drafted
  by AI) and approver visible.
- **FR-011**: AI MUST NOT approve a specification and MUST NOT create tasks in this
  feature.
- **FR-012**: All user-facing strings MUST exist in `pt-BR` and `en-US`.
- **FR-013**: Draft/read routes MUST be capability-shielded consistently with the ideas
  module (edit for mutation, view for reading, 404 non-enumeration).

### Key Entities

- **Specification Version**: one versioned document attached to an Idea — sections map,
  status (`draft` → `current` / `superseded`, or `discarded`), source run (nullable for
  cloned drafts), created/edited/approved metadata.
- **Idea (existing)**: gains the PLANNED transition driven by specification approval.
- **Agent Run (existing)**: produces drafts; traceability anchor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From an APPROVED idea, a member obtains a complete structured draft in
  under 2 minutes end-to-end.
- **SC-002**: 100% of current Specifications are attributable to a human approver and
  (when AI-drafted) a traceable run.
- **SC-003**: Zero specifications become current without the 013 policy check passing.
- **SC-004**: Section edits round-trip losslessly (edit → save → reload identical).
- **SC-005**: With two approved versions, history shows both with correct current flag.

## Assumptions

- The Specification lives in the ideas module (it is the Idea's planning artifact);
  015's project-level SpecKit export remains separate and may later consume current
  Specifications as context.
- Markdown-per-section is the editing granularity; no rich-text editor in this feature.
- 031 (task generation) consumes approved Specifications; out of scope here.
- Mobile: read-only rendering of the current Specification; no mobile editing.
