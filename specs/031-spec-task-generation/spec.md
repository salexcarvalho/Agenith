# Feature Specification: Spec Task Generation

**Feature Branch**: `031-spec-task-generation`

**Created**: 2026-08-20

**Status**: Draft

**Input**: User description: "Generate Tasks from an approved Specification (F1 phase 3; vision §5; ADR 0013). From an Idea's current Specification, a member asks AI to propose a task plan: a set of tasks derived from the specification's implementation outline and requirements, each with title, description, suggested priority and acceptance-criteria references. The proposal is inert (029's pattern). A human reviews — edits titles/descriptions, removes entries, picks the target board and column — and applies it; applying is an INTERNAL_WRITE behind 013's policy check and creates real Tasks (007) attributed to the applying user, each linked to the specification (and through it to the idea), completing the traceability chain Idea → Specification → Task. AI never creates tasks by itself (ADR 0013). Re-generating produces a new proposal; applied plans are history."

## Clarifications

### Session 2026-08-20

- Q: Where do generated tasks land? → A: The reviewer picks the target board and column
  at apply time (defaulting to the project's first board's first column); the generator
  does not choose placement.
- Q: One task plan per specification, or many? → A: One applicable plan per
  Specification at a time — a new generation supersedes a pending plan (029/030's
  discipline); applied plans remain as history.
- Q: What links a Task to its Specification? → A: 007's existing extensibility point
  (`task_spec_refs`) — a link row per created task carrying the specification version id.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Propose a task plan from the approved specification (Priority: P1)

From an Idea whose Specification is current, a member asks for a task plan. The Task
Writing Assistant reads the specification's sections and proposes tasks — each with
title, description and suggested priority — as an inert, reviewable plan traceable to
its Agent Run.

**Why this priority**: The plan is the raw material; nothing applies without it.

**Acceptance Scenarios**:

1. **Given** an Idea with a current Specification and an enabled model, **When** a
   member requests a task plan, **Then** a plan with at least one entry is created,
   every entry has a non-empty title and description, and the producing run records
   usage.
2. **Given** an Idea without a current Specification, **When** a plan is requested,
   **Then** the request is rejected with a legible outcome and no run starts.
3. **Given** a completed plan, **When** the member views it, **Then** entries render
   for review and no Task exists yet.

---

### User Story 2 - Review and apply the plan as real tasks (Priority: P2)

The member edits entries (title/description/priority), removes unwanted ones, picks the
target board/column, and applies. Applying passes 013's INTERNAL_WRITE check; on
success every kept entry becomes a real Task (007) reported by the applying user and
linked to the specification version.

**Acceptance Scenarios**:

1. **Given** a reviewable plan, **When** the member applies it to a board/column,
   **Then** one Task per kept entry exists in that column, reporter = applying user,
   each with a spec link resolving to the specification version and its idea.
2. **Given** a plan entry edited before apply, **When** applied, **Then** the created
   Task carries the edited content.
3. **Given** a project policy requiring approval for internal writes, **When** the
   member applies, **Then** the apply blocks pending an approver and creates nothing
   until approved.
4. **Given** an applied plan, **When** viewed later, **Then** it is read-only history
   showing which tasks it created.

---

### User Story 3 - Re-generate safely (Priority: P3)

Later, after the specification gains a new approved version, the member generates a new
plan; the pending plan (if any) is superseded, applied plans stay history, and nothing
is ever created without a fresh human apply.

**Acceptance Scenarios**:

1. **Given** a pending plan, **When** a new generation completes, **Then** the old plan
   is superseded and only the new one is applicable.
2. **Given** an applied plan, **When** a new plan is generated and applied, **Then**
   earlier tasks are untouched and the new tasks coexist (no dedup in this feature).

---

### Edge Cases

- Model output with zero entries, an empty title, or malformed JSON → the run fails; no
  partial plan (029/030's all-or-nothing discipline).
- Target column deleted between review and apply → apply is rejected with a legible
  outcome; nothing is created.
- Generation requested while one is in flight → busy rejection (schema-enforced).
- Applying user loses task-create capability between generation and apply → denied at
  apply time.
- The specification is superseded between generation and apply → the plan remains
  applicable (it references the version it was generated from, which is immutable).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A member with task-create capability MUST be able to request a task plan
  from an Idea's current Specification; absence of a current Specification is rejected
  with a distinct outcome.
- **FR-002**: Generation MUST execute as an Agent Run (Task Writing Assistant) with
  usage/artifacts recorded, one gateway call, strict-JSON output validated
  all-or-nothing: ≥1 entry, every entry with non-empty title and description; suggested
  priority limited to the product's priority vocabulary.
- **FR-003**: A plan MUST be inert until applied: generating creates no Task and
  modifies no board.
- **FR-004**: At most one applicable plan per Specification: a new generation MUST
  supersede a pending plan and MUST NOT touch applied ones (schema-enforced).
- **FR-005**: Members MUST be able to edit an entry's title/description/priority and
  remove entries while the plan is pending.
- **FR-006**: Applying MUST pass 013's INTERNAL_WRITE policy check before any write;
  blocked applies store the approval request and create nothing until approved
  (poll-on-read re-drive).
- **FR-007**: Applying MUST create one Task (007) per kept entry in the chosen
  board/column, reporter = applying user, and MUST record a specification link per
  created task (007's `task_spec_refs`), resolving to the generating specification
  version.
- **FR-008**: The apply MUST be atomic: a mid-apply failure (e.g. column deleted) MUST
  create nothing and report the cause.
- **FR-009**: Applied plans MUST be immutable history, listing the tasks they created.
- **FR-010**: AI MUST NOT create tasks outside the human apply (ADR 0013).
- **FR-011**: All user-facing strings MUST exist in `pt-BR` and `en-US`.
- **FR-012**: Routes MUST be capability-shielded (task-create for mutation, membership
  for reads, 404 non-enumeration).

### Key Entities

- **Task Plan**: the reviewable proposal — belongs to one Specification version and one
  Agent Run; lifecycle `generating → proposed → applied / superseded / dismissed /
  failed`; holds entries.
- **Plan Entry**: title, description, suggested priority, kept/removed flag, and (after
  apply) the created task id.
- **Task (existing, 007)** / **task_spec_refs (existing extensibility point)**: the
  materialization target and the traceability link.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From a current Specification, a member obtains a reviewable plan in under
  2 minutes end-to-end.
- **SC-002**: 100% of created tasks are attributable (applying user) and traceable
  (task → specification version → idea) via API.
- **SC-003**: Zero tasks are created by generation itself across the test suite.
- **SC-004**: With approval policy at default, 100% of applies block until an eligible
  approver decides.
- **SC-005**: A 10-entry plan applies in a single action, all-or-nothing.

## Assumptions

- The plan lives in the tasks module (its output is Tasks; 007 owns `task_spec_refs`).
- Estimates, assignees, due dates and dependencies are NOT generated — the vision lists
  them on tasks, but they are human planning data; entries carry title/description/
  priority only, editable later like any Task (034 adds schedule fields).
- GitHub issue creation for generated tasks is 032's scope.
- Mobile: read-only; no plan UI on mobile in this feature.
