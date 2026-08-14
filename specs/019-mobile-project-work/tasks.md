# Tasks: Mobile Project Work

**Input**: Design documents from `/specs/019-mobile-project-work/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/mobile-consumed-api.md](contracts/mobile-consumed-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 8 scenarios (RBAC-denied mutation
reflected correctly, Task move produces identical server effect, approval decision parity, AI
suggestion requires acceptance, AI-assistance failure resilience, no new backend endpoint, no
Board-administration exposure, no brainstorm-canvas exposure). Not optional.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P1/P1/P2).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

Extends `apps/mobile/` (018). Tests in `apps/mobile/__tests__/{ideas,tasks,approvals,activity}/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New route/source directories within the existing mobile app.

- [ ] T001 [P] Create route directory scaffolds under `apps/mobile/app/(tabs)/.../projects/[projectId]/{ideas,boards,approvals,activity}/`.
- [ ] T002 [P] Create source directory scaffolds `apps/mobile/src/{ideas,tasks,approvals,activity,ai-assist}/`.
- [ ] T003 [P] Create test directory scaffolds `apps/mobile/__tests__/{ideas,tasks,approvals,activity}/`.

**Checkpoint**: Directory structure exists.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API-call modules for each consumed contract, and the shared AI-assist component,
every user story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [ ] T004 [P] Implement `apps/mobile/src/ideas/api.ts` — calls 006's list/get/create/update/comment endpoints via 018's `client.ts` (contracts/mobile-consumed-api.md).
- [ ] T005 [P] Implement `apps/mobile/src/tasks/api.ts` — calls 007's list/get/update/move endpoints via 018's `client.ts`.
- [ ] T006 [P] Implement `apps/mobile/src/approvals/api.ts` — calls 013's list/get/decide endpoints via 018's `client.ts`.
- [ ] T007 [P] Implement `apps/mobile/src/activity/api.ts` — calls 006/007's activity-history endpoints via 018's `client.ts`.
- [ ] T008 Implement `apps/mobile/src/ai-assist/AiAssistTrigger.tsx` and a corresponding hook — the single shared "request → suggestion → accept/decline" component (research.md Decision 2), calling 012's GENERATE-only run-start endpoint.

### Foundational tests

- [ ] T009 [P] Code-structure test confirming `ideas/api.ts`, `tasks/api.ts`, `approvals/api.ts`, `activity/api.ts` call only pre-existing 006/007/012/013 routes — no new route path introduced (FR-017, SC-005) — `apps/mobile/__tests__/noNewEndpoints.test.ts`.
- [ ] T010 [P] Unit test for `AiAssistTrigger.tsx` confirming suggested content is held in local component state, never written to the target field without an explicit accept action (FR-013, CHK006) — `apps/mobile/__tests__/aiAssist.test.ts`.

**Checkpoint**: Foundation ready — all API-call modules and the shared AI-assist component
testable in isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - User views and manages Ideas on mobile (Priority: P1) 🎯 MVP

**Goal**: Idea list/detail/create/edit/comment screens (FR-001–FR-004).

**Independent Test**: List Ideas, open detail, create/edit, add comment — confirm matches Web
behavior including RBAC denial.

### Tests for User Story 1 ⚠️

- [ ] T011 [P] [US1] Test: Ideas list matches account's Web view (FR-001) — `apps/mobile/__tests__/ideas/list.test.ts`.
- [ ] T012 [P] [US1] Test: Idea detail shows content/state/comments (FR-002) — `apps/mobile/__tests__/ideas/detail.test.ts`.
- [ ] T013 [P] [US1] Test: create/edit submitted through existing API, RBAC enforced server-side (FR-003, SC-001, CHK001) — `apps/mobile/__tests__/ideas/mutate.test.ts`.
- [ ] T014 [P] [US1] Test: add comment appears in thread (FR-004) — `apps/mobile/__tests__/ideas/comments.test.ts`.
- [ ] T015 [P] [US1] Test (negative path): member without edit permission → same denial as Web (User Story 1 scenario 5) — `apps/mobile/__tests__/ideas/rbac.test.ts`.

### Implementation for User Story 1

- [ ] T016 [US1] Implement `apps/mobile/app/.../ideas/index.tsx` (list) (depends on T004).
- [ ] T017 [US1] Implement `apps/mobile/app/.../ideas/[ideaId].tsx` (detail + comments) (depends on T004).
- [ ] T018 [US1] Implement `apps/mobile/app/.../ideas/new.tsx` (create) and edit flow within detail (depends on T004).
- [ ] T019 [US1] Wire `AiAssistTrigger.tsx` (T008) into the Idea editor (FR-013 entry point) (depends on T008, T018).

**Checkpoint**: Idea management independently functional and testable.

---

## Phase 4: User Story 2 - User manages Tasks and moves them between Board columns (Priority: P1)

**Goal**: Task list/detail/edit/move screens (FR-005–FR-008).

**Independent Test**: List Tasks, open detail, edit, move via action sheet — confirm same
atomic/WIP-limit server behavior as Web.

### Tests for User Story 2 ⚠️

- [ ] T020 [P] [US2] Test: Board Task/column view matches Web (FR-005) — `apps/mobile/__tests__/tasks/list.test.ts`.
- [ ] T021 [P] [US2] Test: Task detail shows content/checklist/comments/dependencies (FR-006) — `apps/mobile/__tests__/tasks/detail.test.ts`.
- [ ] T022 [P] [US2] Test: edit submitted through existing API (FR-007) — `apps/mobile/__tests__/tasks/mutate.test.ts`.
- [ ] T023 [P] [US2] Test: move via action-sheet picker → same atomic check-and-move result as Web (FR-008, SC-002, CHK001) — `apps/mobile/__tests__/tasks/move.test.ts`.
- [ ] T024 [P] [US2] Test (negative path): move exceeding WIP limit → clear rejection, not silent allow (FR-008 scenario 5) — `apps/mobile/__tests__/tasks/move.test.ts`.

### Implementation for User Story 2

- [ ] T025 [US2] Implement `apps/mobile/app/.../boards/[boardId]/index.tsx` (depends on T005).
- [ ] T026 [US2] Implement `apps/mobile/app/.../boards/[boardId]/tasks/[taskId].tsx` (detail + edit) (depends on T005).
- [ ] T027 [US2] Implement the move action-sheet/picker component (research.md Decision 1) (depends on T005, T026).
- [ ] T028 [US2] Wire `AiAssistTrigger.tsx` (T008) into the Task editor (depends on T008, T026).

**Checkpoint**: Task management and movement independently functional and testable, layered on
Phase 3's shared foundation.

---

## Phase 5: User Story 3 - User reviews and decides pending approvals on mobile (Priority: P1)

**Goal**: Approval inbox and decision flow (FR-009–FR-011).

**Independent Test**: View inbox, approve/reject with rationale — confirm same audit entry and
self-approval enforcement as Web.

### Tests for User Story 3 ⚠️

- [ ] T029 [P] [US3] Test: inbox matches 013's existing API response for the account (FR-009) — `apps/mobile/__tests__/approvals/inbox.test.ts`.
- [ ] T030 [P] [US3] Test: approve/reject with rationale → same 013 endpoint called, same audit entry (FR-010, SC-003) — `apps/mobile/__tests__/approvals/decide.test.ts`.
- [ ] T031 [P] [US3] Test (negative path): self-approval attempt → same server-side rejection as Web, no separate client check (FR-011, CHK002) — `apps/mobile/__tests__/approvals/decide.test.ts`.
- [ ] T032 [P] [US3] Test: decided request's outcome/rationale remain visible (User Story 3 scenario 4) — `apps/mobile/__tests__/approvals/history.test.ts`.

### Implementation for User Story 3

- [ ] T033 [US3] Implement `apps/mobile/app/.../approvals/index.tsx` (inbox + decision UI) (depends on T006).

**Checkpoint**: Approval inbox independently functional and testable.

---

## Phase 6: User Story 4 - User views Project activity summaries and requests AI writing assistance (Priority: P2)

**Goal**: Activity summary screen, verified AI-assist integration (FR-012–FR-014).

**Independent Test**: View activity summary, request AI assistance on an Idea, confirm acceptance
requirement and failure resilience.

### Tests for User Story 4 ⚠️

- [ ] T034 [P] [US4] Test: activity summary reflects recent Idea/Task/approval events (FR-012) — `apps/mobile/__tests__/activity/summary.test.ts`.
- [ ] T035 [P] [US4] Test: AI suggestion on Idea editor requires explicit acceptance (FR-013, SC-004) — `apps/mobile/__tests__/aiAssist.test.ts` (extends T010).
- [ ] T036 [P] [US4] Test: simulated gateway (011) failure during assistance → manual editing still works (FR-014) — `apps/mobile/__tests__/aiAssist.test.ts`.

### Implementation for User Story 4

- [ ] T037 [US4] Implement `apps/mobile/app/.../activity/index.tsx` (depends on T007).

**Checkpoint**: Activity summary and AI-assistance flow independently verified (AI-assist trigger
itself was already implemented in Phase 2, T008, and wired in Phases 3-4).

---

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T038 [P] Scope-boundary test confirming no Board-administration UI (column create, WIP-limit config) exists anywhere in the mobile app (FR-015) — `apps/mobile/__tests__/scopeBoundaries.test.ts`.
- [ ] T039 [P] Scope-boundary test confirming no spatial brainstorm-canvas UI exists anywhere in the mobile app (FR-016) — `apps/mobile/__tests__/scopeBoundaries.test.ts`.
- [ ] T040 Touch-target/small-screen layout review across all new screens (FR-018).
- [ ] T041 Full quickstart.md validation run (all 4 scenarios) against a local/simulated device.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, independent of US1's specific
  screens but shares Phase 2's foundation) → Phase 5 (US3, independent of US1/US2) → Phase 6 (US4,
  depends on Phase 3/4's editors for AI-assist wiring context, and Phase 2's activity API) → Phase 7
  (Polish).
- US1, US2, US3 (all P1) have no dependency on each other beyond Phase 2's shared foundation — MAY
  be implemented in parallel.

## Parallel Execution Examples

- Within Phase 2: T004-T007 (all API modules, different files) in parallel.
- Within Phase 3: T011-T015 (all test files) in parallel.
- Within Phase 4: T020-T024 (all test files) in parallel.
- Phases 3, 4, and 5 (US1/US2/US3) MAY proceed entirely in parallel once Phase 2 is complete.

## Suggested MVP Scope

User Story 1 + User Story 2 + User Story 3 (Phases 3-5) together: Ideas, Tasks/Board movement, and
approvals — the three P1 stories matching the backlog's own core acceptance baseline ("mobile
supports useful daily project work without desktop"). Activity summaries and AI assistance (Story
4, P2) are valuable refinements layered on top.
