---

description: "Task list for feature 030 — Idea Specification"
---

# Tasks: Idea Specification

**Input**: Design documents from `/specs/030-idea-specification/`

**Tests**: Included per Constitution XVI — RBAC allowed+denied on every route,
approval-blocked coverage, state-guard negatives.

**Organization**: US1 (draft, P1) · US2 (edit+approve, P2) · US3 (versions, P3).

## Phase 1: Setup

- [X] T001 Confirm dev Postgres up, API venv synced, web deps installed

## Phase 2: Foundational

- [X] T002 SpecificationVersion entity, statuses, SECTION_KEYS in apps/api/src/agenith/ideas/domain/entities.py
- [X] T003 [P] Domain errors (IdeaNotApproved, DraftRunning, SpecificationNotFound, SpecificationImmutable, SpecificationNotDraft, UnknownSection, InvalidModelOutput reuse) in apps/api/src/agenith/ideas/domain/errors.py
- [X] T004 IdeaSpecificationModel + 3 constraints in apps/api/src/agenith/ideas/infrastructure/models.py
- [X] T005 Migration 0023_idea_specifications in apps/api/migrations/versions/
- [X] T006 Repository: create/list/get/current/update-section/set-status/supersede in apps/api/src/agenith/ideas/infrastructure/repository.py
- [X] T007 [P] specification_prompt.py: prompt + strict 9-key validation in apps/api/src/agenith/ideas/domain/

## Phase 3: US1 — Draft (P1)

- [X] T008 [US1] draft_specification service (state guard, busy index, run via 012 Project Planner, gateway, validation, persist vN) in apps/api/src/agenith/ideas/application/draft_specification.py
- [X] T009 [US1] Routes POST specifications, GET list, GET current in apps/api/src/agenith/ideas/api/router.py
- [X] T010 [P] [US1] Tests: happy path (9 sections, run traceable), state guards, no-model, invalid output, busy in apps/api/tests/ideas/test_specification_draft.py
- [X] T011 [P] [US1] Tests: RBAC on draft/read routes in apps/api/tests/ideas/test_specification_authz.py
- [X] T012 [US1] Web: specificationClient.ts + Specification tab (request draft, render sections, loading/error) in apps/web/src/features/ideas/
- [X] T013 [P] [US1] i18n keys pt-BR + en-US

## Phase 4: US2 — Edit + approve (P2)

- [X] T014 [US2] edit_specification (section PATCH, draft-only) in apps/api/src/agenith/ideas/application/edit_specification.py
- [X] T015 [US2] approve_specification (013 gate poll-on-read, supersede, current, idea→PLANNED via 006 transition) in apps/api/src/agenith/ideas/application/approve_specification.py
- [X] T016 [US2] discard_specification in apps/api/src/agenith/ideas/application/discard_specification.py
- [X] T017 [US2] Routes PATCH section, POST approve, POST discard in apps/api/src/agenith/ideas/api/router.py
- [X] T018 [P] [US2] Tests: edit round-trip, immutability, approve AUTO (idea PLANNED, attribution), blocked 202 writes nothing then re-drive, discard in apps/api/tests/ideas/test_specification_approve.py
- [X] T019 [US2] Web: section editor (draft only), approve/discard, approval-pending state in apps/web/src/features/ideas/SpecificationTab.tsx
- [X] T020 [P] [US2] Web tests: editor gating by status, 202 rendering in apps/web/tests/ideas/SpecificationTab.test.tsx
- [X] T021 [P] [US2] i18n keys pt-BR + en-US

## Phase 5: US3 — Versions (P3)

- [X] T022 [US3] Tests: v2 draft with v1 current; approve v2 supersedes v1; history lineage in apps/api/tests/ideas/test_specification_versions.py
- [X] T023 [US3] Web: version history list + current flag in SpecificationTab.tsx

## Phase 6: Polish

- [X] T024 [P] check_030_idea_specification.py live validator registered in scripts/validate/run.py
- [X] T025 [P] Docs: AGENTS-AND-SKILLS (Project Planner spec-draft use), GLOSSARY (Specification, version supersession)
- [X] T026 Full gates: pytest + ruff + mypy, vitest + tsc + eslint, validator 030
- [X] T027 Full quickstart validation run (4 scenarios) against a local environment — scenarios 1 (guards) and 4 live via check_030 (11 checks); 2/3 end-to-end via 17 stubbed-transport integration tests (live AI path needs a real provider key; documented skip)

## Dependencies
Phase 2 → all; US1 → US2 → US3 web piece; T015 needs 006 transition + 013 (shipped).

## Implementation strategy
MVP = US1 (a traceable structured draft is standalone value); US2 completes the bridge;
US3 is longevity.
