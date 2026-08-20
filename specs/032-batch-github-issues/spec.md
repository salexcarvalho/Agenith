# Feature Specification: Batch GitHub Issues

**Feature Branch**: `032-batch-github-issues`

**Created**: 2026-08-20

**Status**: Draft

**Input**: User description: "Create GitHub issues for many tasks in one reviewed action, plus a branch-name convention (F2 phase 1; vision §6). Today 016 creates one issue per task through one approval each. This feature adds: (1) batch selection — from a board or a set of tasks, select the ones without an issue and create their issues in one reviewed, approval-gated action; (2) a canonical branch-name suggestion per task (feature/<short-task-ref>-<slug>) shown on the task and included in the issue body, so work started from GitHub uses a name Agenith can later recognize (033's inbound sync will match on it). Agenith remains the task source of truth (ADR 0007); issues are created only after human action under 013's policy (EXTERNAL_WRITE). No inbound sync in this feature."

## Clarifications

### Session 2026-08-20

- Q: What is `<short-task-ref>`? → A: The first 8 hex chars of the task id — stable,
  unique enough for branch names, requires no new sequence column.
- Q: Per-task or per-batch approval? → A: One 013 EXTERNAL_WRITE check per batch — the
  approver reviews the batch summary (count + repository + titles), mirroring how 029/031
  treat a batch as one human decision. Individual 016 creation remains available.
- Q: What happens when some issues in a batch fail at GitHub? → A: Per-item outcomes:
  each task's issue creation is independent at the GitHub boundary (016's semantics);
  the batch reports created/failed per task and never rolls back created issues
  (external writes are not transactional).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create issues for a set of tasks in one action (Priority: P1)

A member opens a board (or an idea's generated tasks), selects tasks without linked
issues, reviews the drafted titles/bodies (task title + description + traceability
footer with the branch suggestion), and submits the batch. Under the project's policy
the batch either proceeds or blocks pending an approver; on success every selected task
has a linked GitHub issue.

**Acceptance Scenarios**:

1. **Given** a linked repository and tasks without issues, **When** a member submits a
   batch under an AUTO policy, **Then** one issue per task is created, each task gains
   its `task_github_refs` link, and the response reports per-task outcomes.
2. **Given** the default policy (EXTERNAL_WRITE → HUMAN_REQUIRED), **When** a batch is
   submitted, **Then** it blocks pending approval and no GitHub call is made until an
   eligible approver approves; the same batch then proceeds.
3. **Given** a task already linked to an issue, **When** it is included in a batch,
   **Then** it is rejected from the selection up front (validation, not partial
   failure).
4. **Given** GitHub failing for one task mid-batch, **When** the batch runs, **Then**
   the remaining tasks still get their issues and the failed task is reported as
   failed with no link row.

---

### User Story 2 - Branch-name suggestion per task (Priority: P2)

Every task exposes a canonical branch suggestion `feature/<ref8>-<slug>`; it renders on
the task detail with a copy affordance and is appended to created issue bodies, so a
developer starting work from GitHub names the branch in a way 033 can later match.

**Acceptance Scenarios**:

1. **Given** any task, **When** its detail is viewed, **Then** the branch suggestion is
   present, derived from the task id and a slug of its title (lowercase, hyphenated,
   ASCII, ≤40 chars of slug).
2. **Given** a batch- or individually-created issue, **When** its body is inspected,
   **Then** it contains the branch suggestion line.

---

### Edge Cases

- Empty selection → rejected up front, no approval request created.
- No repository linked → rejected with 016's existing outcome.
- Batch cap: at most 30 tasks per batch (GitHub secondary rate limits); more is
  rejected with a legible message.
- Tasks from another project in the selection → 404 non-enumeration.
- Titles with only non-ASCII characters → slug falls back to the ref alone.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A member with the existing GitHub-integration capability MUST be able to
  submit a batch of up to 30 task ids for issue creation against the project's linked
  repository.
- **FR-002**: The batch MUST be validated up front: every task exists in the project,
  none already linked, selection non-empty and ≤30 — any violation rejects the whole
  batch before any policy check or GitHub call.
- **FR-003**: The batch MUST pass one 013 EXTERNAL_WRITE policy check; blocked batches
  store the request and make no GitHub call until approved (poll-on-read re-drive).
- **FR-004**: On execution, each task's issue is created independently via the existing
  016 GitHub boundary; the result MUST report per-task outcomes (created with URL /
  failed with reason) and MUST NOT roll back created issues.
- **FR-005**: Each created issue's body MUST include the task description and a
  traceability footer: Agenith task reference and the canonical branch suggestion.
- **FR-006**: Every task MUST expose a canonical branch suggestion
  `feature/<first-8-hex-of-task-id>-<slug-of-title>`, computed deterministically; the
  API exposes it on task detail.
- **FR-007**: Agenith remains the source of truth (ADR 0007): nothing in this feature
  reads back from GitHub beyond 016's existing status poll.
- **FR-008**: All user-facing strings MUST exist in `pt-BR` and `en-US`.
- **FR-009**: Routes MUST be capability-shielded consistently with 016.

### Key Entities

- **Issue Batch (transient)**: not persisted as its own aggregate — the 013 request's
  action_context carries the task ids and repository (016's stash pattern); per-task
  outcomes are the response and the created `task_github_refs` rows are the durable
  record.
- **Branch suggestion (derived)**: pure function of task id + title; no storage.

## Success Criteria *(mandatory)*

- **SC-001**: 10 tasks gain linked issues in one human action (plus one approval when
  policy demands) — versus 10 approvals today.
- **SC-002**: 100% of created issues contain the traceability footer with a branch
  suggestion that regenerates identically from the task.
- **SC-003**: A partial GitHub failure never leaves a link row without an issue or an
  issue without a link row.
- **SC-004**: Zero GitHub calls occur before policy resolution on blocked batches.

## Assumptions

- 016's single-issue flow, PAT connection and repository linking are unchanged.
- The board UI offers batch selection only for tasks without existing links; the ideas
  task-plan panel (031) can deep-link here later, not in this feature.
- Issue labels/assignees/milestones are out of scope (033+).
