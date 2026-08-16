---

description: "Task list for feature 026 — API-Frontend Parity Closeout"
---

# Tasks: API-Frontend Parity Closeout

**Input**: Design documents from `/specs/026-api-frontend-parity-closeout/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/existing-endpoints.md, quickstart.md

**Tests**: Included per Constitution XVI — the approval-cancellation authorization fix needs a
real regression test; frontend gaps need author/initiator-visibility coverage (the RBAC-shaped
negative-path class here, since the server remains the enforcement authority).

**Organization**: Grouped by user story per spec.md priorities — US1 (Workspace roles + Ideas,
P1) · US2 (Task comments + approval cancel, P1) · US3 (memory + AI usage, P2) · US4 (sign out
everywhere, P3).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Confirm `agenith-test-pg` running and both `apps/api/.venv` and `apps/web` dependencies installed (environment check only, no file changes)

---

## Phase 2: Foundational — approval cancellation authorization fix

**Purpose**: The one real backend finding (data-model.md) must land before US2's cancel UI ships, otherwise the UI would expose an action the server doesn't correctly gate.

- [X] T002 [P] Contract test `test_cancel_request_forbidden_for_non_initiator` in `apps/api/tests/approvals/test_cancel_request.py` (new file if none exists, else append): a Project member who is not the request's `initiating_actor_id` attempts cancel → `403`; the actual initiator still succeeds → `200`
- [X] T003 Add `NotRequestInitiator` to `apps/api/src/agenith/approvals/domain/errors.py`
- [X] T004 Update `cancel_request` in `apps/api/src/agenith/approvals/application/cancel_request.py` to raise `NotRequestInitiator` when `actor_user_id != request.initiating_actor_id`
- [X] T005 Update `cancel_request_route` in `apps/api/src/agenith/approvals/api/router.py` to catch `NotRequestInitiator` → `403`

**Checkpoint**: `pytest tests/approvals/` green, `ruff`/`mypy` clean, before any US2 frontend work.

---

## Phase 3: User Story 1 — Workspace roles + Idea edit/transition/comments (P1)

- [X] T006 [P] [US1] Add `updateWorkspaceMember(workspaceId, userId, role)` to `apps/web/src/features/members/api/membersClient.ts`
- [X] T007 [US1] Add a role-edit dialog to `apps/web/src/features/members/WorkspaceMembers.tsx` (mirror `OrganizationMembers.tsx`'s existing edit-dialog pattern)
- [X] T008 [P] [US1] Add `updateIdea`, `transitionIdea`, `updateIdeaComment`, `deleteIdeaComment`, and an `IdeaCommentDto` type to `apps/web/src/features/ideas/api/ideasClient.ts` (parsing comment fields from the existing activity-event `data`, per data-model.md)
- [X] T009 [US1] Add an edit form (title/description/tags) and a state-transition control to `apps/web/src/features/ideas/IdeaDetail.tsx`
- [X] T010 [US1] Add author-gated edit/delete controls on Idea comments in `apps/web/src/features/ideas/IdeaDetail.tsx`, fetching the current user id via the existing `fetchProfile()` pattern (mirroring `Topbar.tsx`)
- [X] T011 [P] [US1] i18n: add `en-US`/`pt-BR` keys for workspace role editing and Idea edit/transition/comment-edit/delete in `apps/web/src/i18n/messages.ts`
- [X] T012 [US1] Vitest: `apps/web/tests/members/WorkspaceMembers.test.tsx` (role change updates the list) and extend/add `apps/web/tests/ideas/IdeaDetail.test.tsx` (edit, transition, comment edit/delete visible only to the author)

**Checkpoint**: US1 independently demoable.

---

## Phase 4: User Story 2 — Task comments + approval cancellation (P1)

- [X] T013 [P] [US2] Add `updateTaskComment`, `deleteTaskComment` to `apps/web/src/features/tasks/api/tasksClient.ts`
- [X] T014 [US2] Add author-gated edit/delete controls on Task comments in `apps/web/src/features/tasks/TaskDetail.tsx`, fetching current user id via `fetchProfile()`
- [X] T015 [P] [US2] Add `cancelRequest(projectId, requestId)` to `apps/web/src/features/approvals/api/approvalsClient.ts`
- [X] T016 [US2] Add a Cancel action to `apps/web/src/features/approvals/ApprovalDetail.tsx`, shown only when `request.initiating_actor_id` matches the current user (via `fetchProfile()`) and `request.status === 'pending'`
- [X] T017 [P] [US2] i18n: add `en-US`/`pt-BR` keys for Task comment edit/delete and approval cancellation
- [X] T018 [US2] Vitest: extend `apps/web/tests/tasks/TaskDetail.test.tsx` (comment edit/delete author-gating) and `apps/web/tests/approvals/ApprovalDetail.test.tsx` (new — cancel visible/hidden by initiator match, disabled/absent when not pending)

**Checkpoint**: US2 independently demoable.

---

## Phase 5: User Story 3 — Project memory review + AI usage report (P2)

- [X] T019 [P] [US3] Add `deleteMemoryRecord(projectId, recordId)`, `fetchMemoryFrom(projectId, sourceProjectId)` to `apps/web/src/features/agents/api/agentsClient.ts`
- [X] T020 [US3] Build `apps/web/src/features/agents/MemoryRecordsList.tsx`: lists the project's own memory records (via existing `fetchProjectMemory`) with a delete action per row, plus a "review memory from…" sub-section listing active inbound grants (`grant.target_project_id === projectId && !grant.revoked_at` from the already-fetched grants) and showing that source project's records on selection
- [X] T021 [US3] Wire `MemoryRecordsList` into `apps/web/src/features/agents/AgentsPage.tsx`
- [X] T022 [P] [US3] Add `fetchProjectUsage(projectId)` and `ProjectUsageDto` to `apps/web/src/features/ai-admin/api/aiAdminClient.ts`
- [X] T023 [US3] Build `apps/web/src/features/ai-admin/ProjectUsageReport.tsx` (request count + summed estimated cost, zero-state when empty, mirroring `UsageDashboard.tsx`'s `cost_is_estimate`-labeling pattern) and wire it into the project's own navigation (not the org-wide AI admin page)
- [X] T024 [P] [US3] i18n: add `en-US`/`pt-BR` keys for memory record deletion, cross-project review, and project usage report
- [X] T025 [US3] Vitest: `apps/web/tests/agents/MemoryRecordsList.test.tsx` (delete + cross-project review) and `apps/web/tests/ai-admin/ProjectUsageReport.test.tsx` (zero-state + populated state)

**Checkpoint**: US3 independently demoable.

---

## Phase 6: User Story 4 — Sign out everywhere (P3)

- [X] T026 [US4] Add a "sign out everywhere" button to the `sessions` view in `apps/web/src/auth/AuthShell.tsx`, calling the already-existing `logoutAll()` and returning to the `login` view on success
- [X] T027 [P] [US4] i18n: add `en-US`/`pt-BR` keys for the sign-out-everywhere action
- [X] T028 [US4] Vitest: extend an existing AuthShell-adjacent test or add `apps/web/tests/auth/AuthShellSignOutEverywhere.test.tsx` covering the click → `logoutAll` call → view reset

**Checkpoint**: US4 independently demoable.

---

## Phase 7: Polish & Cross-Cutting

- [X] T029 [P] Update `specs/024-product-convergence/api-frontend-parity.md` rows for Workspaces/Ideas/Boards-tasks/Approvals/Agents-runs/AI administration/Identity to reflect closure, and remove the now-closed items from "Confirmed missing product work" (items 4 and 5; note item 1/2/3 remnants — org/workspace switching UX and invitations discovery — remain open and out of scope per spec Assumptions)
- [X] T030 Run full backend gate: `ruff check src tests`, `mypy src`, full `pytest` suite
- [X] T031 Run full frontend gate: `npx vitest run`, `npm run build`, `tsc --noEmit`
- [X] T032 Execute quickstart.md manual scenario checklist end-to-end

---

## Dependencies

- Phase 1 → Phase 2 (foundational fix) → all user story phases that touch approval cancellation (US2). US1, US3, US4 do not depend on Phase 2 and could proceed in parallel with it, but Phase 2 is small and sequenced first for simplicity.
- US1/US2/US3/US4 touch entirely disjoint files and have no cross-dependencies — any order after Phase 2 is valid.
- Phase 7 depends on all four user stories being checkpointed.

## Implementation strategy — MVP first

1. Phase 1 + Phase 2 (small, required for US2's Cancel action to be safe to ship).
2. US1 (P1) and US2 (P1) — the two highest-frequency-surface gaps (Ideas/Tasks/Workspace admin, Approval initiator control).
3. US3 (P2) — oversight/audit surfaces.
4. US4 (P3) — smallest single-button gap, ship last.
