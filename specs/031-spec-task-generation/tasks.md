---

description: "Task list for feature 031 — Spec Task Generation"
---

# Tasks: Spec Task Generation

**Input**: Design documents from `/specs/031-spec-task-generation/`

**Tests**: Included per Constitution XVI — RBAC allowed+denied, approval-blocked,
atomicity negatives.

**Organization**: US1 (generate, P1) · US2 (review+apply, P2) · US3 (re-generate, P3).

## Phase 1: Setup
- [X] T001 Confirm dev Postgres up, venv synced, web deps installed

## Phase 2: Foundational
- [X] T002 TaskPlan/TaskPlanEntry entities + statuses in apps/api/src/agenith/tasks/domain/entities.py
- [X] T003 [P] Domain errors in apps/api/src/agenith/tasks/domain/errors.py
- [X] T004 Models: task_plans, task_plan_entries, task_spec_refs.specification_id in apps/api/src/agenith/tasks/infrastructure/models.py
- [X] T005 Migration 0024_task_plans (additive) in apps/api/migrations/versions/
- [X] T006 Repository: plan/entry CRUD, supersede, mark-applied in apps/api/src/agenith/tasks/infrastructure/repository.py
- [X] T007 [P] task_plan_prompt.py: prompt + strict array validation in apps/api/src/agenith/tasks/domain/

## Phase 3: US1 — Generate (P1)
- [X] T008 [US1] generate_task_plan service (current-spec guard, busy, run via Task Writing Assistant, validation, supersession) in apps/api/src/agenith/tasks/application/generate_task_plan.py
- [X] T009 [US1] Routes POST idea task-plans, GET list, GET plan in apps/api/src/agenith/tasks/api/router.py
- [X] T010 [P] [US1] Tests: happy path, no-current-spec, no-model, invalid output, busy, board untouched in apps/api/tests/tasks/test_task_plan_generate.py
- [X] T011 [P] [US1] Tests: RBAC in apps/api/tests/tasks/test_task_plan_authz.py

## Phase 4: US2 — Review + apply (P2)
- [X] T012 [US2] review service (edit entry, proposed-only) in apps/api/src/agenith/tasks/application/review_task_plan.py
- [X] T013 [US2] apply_task_plan (013 gate poll-on-read, target validation, atomic create via 007 create_task, spec refs, entry task ids) in apps/api/src/agenith/tasks/application/apply_task_plan.py
- [X] T014 [US2] dismiss service in apps/api/src/agenith/tasks/application/dismiss_task_plan.py
- [X] T015 [US2] Routes PATCH entry, POST apply, POST dismiss in apps/api/src/agenith/tasks/api/router.py
- [X] T016 [P] [US2] Tests: apply happy (edited title, removed entry skipped, reporter, spec ref), blocked 202 creates nothing then re-drive, invalid target atomicity, dismiss in apps/api/tests/tasks/test_task_plan_apply.py
- [X] T017 [US2] Web: taskPlanClient.ts + TaskPlanPanel (generate from current spec, entry editor, board/column picker, apply/dismiss, pending state) wired from SpecificationPanel in apps/web/src/features/ideas/
- [X] T018 [P] [US2] Web tests in apps/web/tests/ideas/TaskPlanPanel.test.tsx
- [X] T019 [P] [US2] i18n pt-BR + en-US

## Phase 5: US3 — Re-generate (P3)
- [X] T020 [US3] Tests: supersession of proposed, applied plans immutable with created ids in apps/api/tests/tasks/test_task_plan_supersession.py

## Phase 6: Polish
- [X] T021 [P] check_031_task_plans.py live validator registered in scripts/validate/run.py
- [X] T022 [P] Docs: AGENTS-AND-SKILLS (Task Writing Assistant plan use), GLOSSARY (Task plan)
- [X] T023 Full gates: pytest + ruff + mypy, vitest + tsc + eslint, validator 031
- [X] T024 Full quickstart validation run (4 scenarios) against a local environment — guards/RBAC live via check_031 (8 checks); AI path via 10 stubbed-transport integration tests (live path needs a real key + 030 cascade; documented skip)

## Dependencies
Phase 2 → all; US1 → US2 → US3; T013 needs 007 create_task + 013 (shipped) + 030 (this stack).

## Implementation strategy
MVP = US1+US2 together (a plan without apply is advice; the chain closes on apply).
