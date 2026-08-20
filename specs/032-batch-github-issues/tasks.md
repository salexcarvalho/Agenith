---

description: "Task list for feature 032 — Batch GitHub Issues"
---

# Tasks: Batch GitHub Issues

**Input**: Design documents from `/specs/032-batch-github-issues/`

**Tests**: Included per Constitution XVI.

**Organization**: US1 (batch, P1) · US2 (branch suggestion, P2).

## Phase 1: Setup
- [ ] T001 Confirm dev stack up, venvs synced

## Phase 2: Foundational
- [X] T002 branch_name.py: deterministic feature/<ref8>-<slug> with ASCII slug + fallback in apps/api/src/agenith/tasks/domain/
- [X] T003 [P] Unit tests for branch_name (slug, non-ASCII fallback, determinism, 40-char cap) in apps/api/tests/tasks/test_branch_suggestion.py

## Phase 3: US1 — Batch creation (P1)
- [X] T004 [US1] create_issue_batch service: validation (empty/cap/linked/foreign), one 013 EXTERNAL_WRITE check w/ action_context stash, per-task execution at 016's boundary, per-task outcomes in apps/api/src/agenith/integrations/github/application/create_issue_batch.py
- [X] T005 [US1] Traceability footer (task ref + branch suggestion) appended to issue bodies in both single (016) and batch paths
- [X] T006 [US1] Route POST /projects/{id}/github/issue-batches in apps/api/src/agenith/integrations/github/api/router.py
- [X] T007 [P] [US1] Tests: batch happy, validation guards, blocked-then-approved re-drive with zero calls while blocked, partial failure outcomes in apps/api/tests/integrations/github/test_issue_batch.py
- [X] T008 [P] [US1] Tests: RBAC in the same file
- [X] T009 [US1] Web: board batch selection + action, per-task outcome rendering, approval-pending state in apps/web/src/features/boards/BoardDetail.tsx
- [X] T010 [P] [US1] Web tests in apps/web/tests/boards/IssueBatch.test.tsx
- [X] T011 [P] [US1] i18n pt-BR + en-US

## Phase 4: US2 — Branch suggestion (P2)
- [X] T012 [US2] Task detail response +branch_suggestion in apps/api/src/agenith/tasks/api/router.py
- [X] T013 [US2] Web: suggestion + copy on TaskDetail in apps/web/src/features/tasks/TaskDetail.tsx
- [X] T014 [P] [US2] Tests: API field + web copy affordance

## Phase 5: Polish
- [X] T015 [P] check_032_issue_batches.py registered in scripts/validate/run.py
- [X] T016 [P] Docs: GITHUB-INTEGRATION.md (batch + branch convention)
- [X] T017 Full gates + quickstart validation run
