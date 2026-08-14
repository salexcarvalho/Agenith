# Feature Specification: Boards & Tasks

**Feature Branch**: `007-boards-tasks`

**Created**: 2026-08-13

**Status**: Draft

**Input**: User description: "Implement multiple project boards, configurable columns and
human-managed tasks with collaboration primitives. Sources: PRD §11 (Boards — multiple boards per
Project, default template Backlog/To Do/In Progress/Review/Done, customizable columns, future WIP
limits), §12 (Tasks — title, rich description, project, board/column placement, status, priority,
assignee(s), reporter, labels, due date, checklist, attachments, comments, dependencies, links to
Idea/Spec/GitHub, activity history; domain must be evolvable to Epic/Story/Feature/Bug/Subtask
without redesigning authorization/integrations; AI may suggest task content, human decides
create/update), Constitution II/III (human-owned decisions), IV (tenant isolation), XII
(auditability). In scope: multiple boards per Project, board columns with ordering and optional WIP
limit, Task CRUD and movement, priority/assignee/due-date/labels, checklists/comments/dependencies,
Task links back to originating Idea (006) when applicable, activity/audit events. Out of scope:
epic/story hierarchy, automatic AI task generation, advanced workflow automation. Attachments
(→008), GitHub links (→016), and Spec links (→015) are built as structural extensibility hooks only
in this feature — no file storage, GitHub API, or SpecKit integration logic is implemented here,
matching the precedent set in 006's IdeaValidationArtifact pattern. Dependencies
003-organization-workspace-project, 004-rbac-membership-invitations,
005-i18n-theme-design-system — all prepared this session, provisional pending human review."

## Clarifications

### Session 2026-08-13

- Q: When a column has a WIP limit and it's already at capacity, should moving a Task into it be
  strictly blocked, or allowed with a warning? → A: Strictly blocked (409 rejection) — consistent
  with every other hard constraint already established in this codebase (003's archive-block, 004's
  last-owner-guard, 006's terminal-state-immutability); confirms FR-008's existing wording.
- Q: When a Task has multiple assignees, is there a primary/secondary distinction, or are all
  assignees equal? → A: Flat list of equal assignees, no primary distinction — matches PRD §12's
  literal "assignee(s)" phrasing with no primary/secondary concept mentioned.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Project member manages multiple boards (Priority: P1)

An authorized Project member creates one or more Boards within a Project, each starting with a
default column template, and can rename or reorder columns to fit how their team works.

**Why this priority**: Boards are the container every Task lives in — nothing else in this feature
has meaning without at least one Board existing.

**Independent Test**: Can be fully tested by a Project member creating a Board, confirming it starts
with the default column template, then renaming and reordering its columns.

**Acceptance Scenarios**:

1. **Given** a Project the user is a member of, **When** they create a Board with a name, **Then**
   the Board is created with the default column set (Backlog, To Do, In Progress, Review, Done) in
   that order.
2. **Given** an existing Board, **When** an authorized member renames a column or reorders columns,
   **Then** the change is persisted and reflected immediately; existing Tasks in a renamed column
   remain in that column (renaming does not move Tasks).
3. **Given** a Project, **When** a second, independent Board is created within it, **Then** both
   Boards coexist independently — Tasks in one Board are never visible as being "in" the other.
4. **Given** a user with no membership in a Project, **When** they attempt to create or modify a
   Board within it, **Then** the system denies the action.

---

### User Story 2 - Project member creates and manages tasks (Priority: P1)

An authorized Project member creates a Task on a Board (in a specific column), sets its core
attributes (title, description, priority, assignee(s), due date, labels), and edits them as work
progresses.

**Why this priority**: Equal priority to Story 1 — Tasks are the actual unit of work this feature
exists to manage; a Board with no Tasks has no product value.

**Independent Test**: Can be fully tested by a Project member creating a Task in a specific
Board/column with a title and other attributes, confirming it's retrievable with those attributes,
then editing them.

**Acceptance Scenarios**:

1. **Given** a Board with columns, **When** an authorized member creates a Task with a title in a
   specific column, **Then** the Task is created, placed in that column, attributed to them as
   reporter, with creation/update timestamps.
2. **Given** an existing Task, **When** an authorized member sets its priority, assignee(s), due
   date, or labels, **Then** the changes are persisted and reflected immediately.
3. **Given** a Task title that is empty or exceeds a reasonable maximum length, **When** a user
   attempts to create or update it, **Then** the system rejects the request and explains the
   violated rule.
4. **Given** a Task assigned to a user, **When** that user's Project membership is later revoked
   (004), **Then** the Task retains its historical assignee attribution but the revoked user can no
   longer act on it (consistent with 006's revoked-author precedent).

---

### User Story 3 - Project member moves tasks between columns and boards (Priority: P1)

An authorized Project member drags/moves a Task from one column to another (or reorders it within a
column), with the movement being ordered (a stable position, not just a bucket) and safe under
concurrent moves by different members.

**Why this priority**: Equal priority — task movement across a board's workflow is the core
interaction Boards exist to support (PRD §11/§12); without it, Boards are just a static list.

**Independent Test**: Can be fully tested by moving a Task from one column to another, confirming
its new position is persisted and correctly ordered relative to other Tasks in that column, and
that two simultaneous conflicting moves resolve deterministically without data loss.

**Acceptance Scenarios**:

1. **Given** a Task in one column, **When** an authorized member moves it to a different column,
   **Then** the Task's column and position are updated and persisted.
2. **Given** multiple Tasks in a column, **When** a member reorders one relative to the others,
   **Then** the new relative order is persisted and reflected for all viewers.
3. **Given** a column with an optional WIP limit set, **When** a member attempts to move a Task into
   that column beyond its limit, **Then** the system rejects the move and reports the limit.
4. **Given** two members simultaneously moving the same Task to different columns, **When** both
   requests are processed, **Then** exactly one move succeeds atomically; the other is evaluated
   against the Task's resulting position and either reconciled or rejected — no silent data loss or
   duplicate Task state.

---

### User Story 4 - Team collaborates on a task via checklists, comments, and dependencies (Priority: P2)

Project members add checklist items to track sub-steps within a Task, comment to discuss it, and
declare dependencies between Tasks (this Task blocks/is blocked by another), with all of this
visible in the Task's activity history.

**Why this priority**: Second priority — collaboration primitives add depth once Tasks exist and can
be moved (Stories 1-3), consistent with how 006 sequenced its own comments/history story after core
CRUD/lifecycle.

**Independent Test**: Can be fully tested by adding checklist items to a Task, checking some off,
commenting, declaring a dependency on another Task, and confirming the activity history reflects all
of it chronologically.

**Acceptance Scenarios**:

1. **Given** a Task, **When** an authorized member adds a checklist item and later marks it
   complete, **Then** both actions are persisted and visible to other members with access.
2. **Given** a Task, **When** an authorized member comments on it, **Then** the comment is persisted
   with author/timestamp, following the same flat (non-threaded) pattern established in 006.
3. **Given** two Tasks within the same Project, **When** an authorized member declares that one
   depends on (is blocked by) the other, **Then** the dependency is recorded and visible on both
   Tasks.
4. **Given** a Task with comments, checklist changes, moves, and dependency declarations, **When** a
   member views its activity history, **Then** all of these appear in one chronological timeline,
   consistent with 006's merged-history pattern.

---

### User Story 5 - Idea converts into a linked task (Priority: P3)

A Project member creates a Task that references the Idea (006) it originated from, so the
connection between "why we're doing this" and "the work item tracking it" is preserved.

**Why this priority**: Lowest priority — it's a valuable traceability link, but the feature is fully
functional without it (a Task can exist with no Idea origin), so it's additive rather than
foundational.

**Independent Test**: Can be fully tested by creating a Task with an explicit reference to an
existing Idea in the same Project, confirming the link is visible from the Task and (optionally)
discoverable from the Idea side.

**Acceptance Scenarios**:

1. **Given** an Idea in the same Project (any lifecycle state), **When** a member creates a Task and
   references that Idea, **Then** the Task records the link, visible when viewing the Task.
2. **Given** an attempt to link a Task to an Idea in a *different* Project, **When** submitted,
   **Then** the system rejects it — a Task's Idea link MUST stay within the same Project's tenant
   boundary (Constitution IV).

---

### Edge Cases

- What happens when a Board's last column is deleted while it still contains Tasks? The system MUST
  block deleting a column that still contains Tasks, symmetric with 003's Workspace-archive-block
  pattern — reporting how many Tasks are blocking the deletion, never silently orphaning or
  cascade-deleting Tasks.
- What happens when a Task has multiple assignees and one is removed from the Project? Consistent
  with User Story 2 scenario 4 — historical attribution is retained, the Task remains valid with its
  remaining assignee(s), no cascading deletion of the Task.
- What happens when a dependency would create a cycle (Task A blocks B, B blocks A)? The system MUST
  reject a dependency declaration that would create a cycle in the same Project's dependency graph.
- What happens to a Task's checklist item ordering when items are added/removed concurrently by
  different members? Same optimistic-concurrency approach as Task movement (User Story 3 scenario
  4) — applied at the checklist-item level.
- What happens when someone attempts to move a Task to a column in a *different* Board within the
  same Project? This feature treats Boards as independent containers within a Project (User Story 1
  scenario 3) — moving a Task across Boards is out of this feature's scope; a Task belongs to
  exactly one Board for its lifetime here (re-platforming a Task to a different Board, if ever
  needed, is a distinct future capability, not implied by this feature's requirements).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow an authorized Project member to create a Board within a Project
  with a name, automatically provisioning the default column template (Backlog, To Do, In Progress,
  Review, Done) in that order.
- **FR-002**: The system MUST allow a Project to own multiple independent Boards, each with its own
  isolated column/Task set — no Task MUST appear as belonging to more than one Board.
- **FR-003**: The system MUST allow an authorized member to rename, reorder, add, or remove a
  Board's columns, and to set an optional WIP (work-in-progress) limit per column.
- **FR-004**: The system MUST block deleting a column that still contains one or more Tasks,
  reporting how many Tasks are blocking the deletion (Edge Cases), symmetric with 003's Workspace
  archive-block pattern (FR-006 there).
- **FR-005**: The system MUST allow an authorized Project member to create a Task within a specific
  Board/column, with at minimum a title; reporter and creation/update timestamps MUST be recorded
  automatically (Constitution XII).
- **FR-006**: The system MUST allow an authorized member to set/edit a Task's title, rich
  description, priority, assignee(s), due date, and labels.
- **FR-007**: The system MUST allow an authorized member to move a Task between columns (within the
  same Board) and to reorder Tasks within a column, persisting a stable position, not just a column
  bucket assignment.
- **FR-008**: A Task movement into a column with a WIP limit already at capacity MUST be rejected,
  reporting the limit (User Story 3 scenario 3). This check and the move itself MUST be evaluated
  atomically — no window MUST exist where two concurrent moves can both pass the limit check before
  either commits (the same atomicity concern FR-009 addresses for position conflicts applies here).
- **FR-009**: Concurrent conflicting Task-movement or checklist-item operations on the same Task
  MUST be resolved without data loss, using an optimistic-concurrency approach (matching 006's
  FR-012 pattern): the losing concurrent request MUST be rejected (not silently reconciled or
  merged) when the Task/item's state has changed since the losing request last read it. A rejected
  request is surfaced to its caller as an explicit conflict response; retry-with-fresh-state is the
  caller's responsibility, not an automatic system behavior in this feature's scope. Lowering a
  column's WIP limit below its current Task count MUST NOT force any correction — existing Tasks
  remain in place; only new moves into that column are subject to the (now lower) limit.
- **FR-010**: The system MUST allow authorized members to add checklist items to a Task and mark
  them complete/incomplete.
- **FR-011**: The system MUST allow authorized members to comment on a Task, as a flat chronological
  list with no threading, consistent with 006's Clarifications decision.
- **FR-012**: The system MUST allow authorized members to declare a dependency between two Tasks in
  the same Project (one blocks/is blocked by another), and MUST reject any dependency declaration
  that would create a cycle of any length in that Project's dependency graph — not only a direct
  two-Task cycle (A blocks B, B blocks A), but also any longer chain that would close a loop (e.g.,
  A blocks B, B blocks C, C blocks A) (Edge Cases).
- **FR-013**: The system MUST provide a single chronological activity history per Task, merging
  moves, checklist changes, comments, and dependency declarations into one timeline, consistent with
  006's merged-history pattern (FR-010 there).
- **FR-014**: The system MUST allow a Task to optionally reference the Idea (006) it originated
  from, and MUST reject a link to an Idea outside the Task's own Project (Constitution IV, User
  Story 5 scenario 2).
- **FR-015**: The Task data model MUST include structural extensibility points — not functioning
  integrations — for future attachments (008), GitHub links (016), and Spec links (015), each
  populated by nothing in this feature (human-confirmed scope decision: structural hooks only, same
  pattern as 006's `IdeaValidationArtifact`).
- **FR-016**: The Task data model MUST be evolvable to a richer type hierarchy (Epic/Story/
  Feature/Bug/Subtask, per PRD §12) without redesigning authorization or integration points — this
  feature MUST NOT implement that hierarchy itself, only avoid modeling choices that would block it
  later (e.g., a `task_type` field defaulting to a single value now, extensible later, rather than a
  schema requiring redesign).
- **FR-017**: The system MUST enforce, server-side, that only an authorized Project member may
  create, edit, move, comment on, or otherwise act on a Board/Task/checklist item/comment —
  authorization is never inferred from client input (Constitution IV, reusing 004's capability-check
  pattern, extended per 006's precedent of adding feature-specific capabilities to 004's matrix).
- **FR-018**: The system MUST NOT provide any mechanism for autonomous or AI-initiated creation of
  Tasks or Task sets in this feature's scope (Constitution II, backlog non-goal) — every Task MUST
  be created by an identifiable human actor.
- **FR-019**: The system MUST NOT reveal the existence of a Board, Task, comment, or checklist item
  to a user without valid Project access, consistent with the non-enumeration discipline established
  in 002/003/004/006.

### Key Entities

- **Board**: Belongs to exactly one Project. Has a name, an ordered set of Columns, creation/update
  timestamps.
- **Column**: Belongs to exactly one Board. Has a name, a position (ordering), an optional WIP
  limit.
- **Task**: Belongs to exactly one Board and one Column at a time (FR-002). Has a title, rich
  description, status (derived from column, or an explicit field — plan-level detail), priority,
  assignee(s), reporter, labels, due date, position (ordering within column), optional Idea link
  (FR-014), creation/update timestamps. `task_type` extensibility field defaults to a single value
  in this feature (FR-016).
- **TaskChecklistItem**: Belongs to exactly one Task. Has text, a completed boolean, position.
- **TaskComment**: Belongs to exactly one Task. Flat, non-threaded (FR-011), following 006's
  `IdeaComment` shape (author, body, edited/deleted markers).
- **TaskDependency**: Records a directed blocks/blocked-by relationship between two Tasks in the
  same Project; cycle-checked at creation (FR-012).
- **TaskAttachmentRef / TaskGithubRef / TaskSpecRef** (structural extensibility points, FR-015):
  Minimal related entities/nullable fields capable of holding a future attachment/GitHub/Spec
  reference; populated by nothing in this feature.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A Project can have 2 or more independently functioning Boards, with zero Tasks ever
  appearing as belonging to more than one Board, verified by a representative test suite.
- **SC-002**: 100% of Task movements and reorderings persist a stable, correctly-ordered position,
  verified across a representative sequence of moves.
- **SC-003**: Zero Task movements are lost or silently overwritten under concurrent conflicting
  moves, verified by a representative concurrency test.
- **SC-004**: 100% of Board/Task/comment/checklist read and write requests are authorized
  server-side; no Project-membership check exists only in client-side code.
- **SC-005**: 100% of Task creations have an identifiable human reporter — zero Tasks are created
  without one, verified by a representative test suite (Constitution II).
- **SC-006**: Adding the attachment/GitHub/Spec-link functionality (008/015/016) requires zero
  breaking schema changes to the core Task table when verified against those later features'
  designs (structural review, not a runtime metric) — mirrors 006's SC-005.

## Assumptions

- "Authorized Project member" for Board/Task actions follows 004's Project role capability matrix,
  extended with Board/Task-specific capabilities the same way 006 extended it for Idea capabilities
  — a plan-level mapping, not a new RBAC decision.
- Task `status` is treated as derived from column placement in this feature (moving to "Done"
  column implies done status) rather than a fully independent field decoupled from column — this is
  a reasonable default consistent with typical kanban-board products and the PRD's board-centric
  framing; a fully decoupled status field is not precluded from being added later if a future
  feature needs it.
- Attachments/GitHub-links/Spec-links are structural hooks only in this feature (human-confirmed via
  AskUserQuestion this session) — no file storage, GitHub API, or SpecKit integration logic is
  built here.
- This feature builds on 003/004/005/006's patterns as provisional dependencies (003/004/005
  prepared this session pending human review; 006 also prepared this session, same status) — if
  human review of any of them materially changes tenancy/RBAC/i18n/Idea-linkage shape, this feature
  requires revalidation.
- Cross-Board Task movement (moving a Task from one Board to another within the same Project) is out
  of scope (Edge Cases) — not requested by the backlog brief and not implied by PRD §11/§12.
