---

description: "Task list for feature 029 — AI Board Analysis"
---

# Tasks: AI Board Analysis

**Input**: Design documents from `/specs/029-ai-board-analysis/`

**Tests**: Included per Constitution XVI — every new route gets allowed + denied RBAC
coverage; the apply path gets approval-blocked coverage (013); the trigger path gets
busy/empty/too-large/no-model negative coverage.

**Organization**: US1 (analyze & review, P1) · US2 (apply as human decision, P2) ·
US3 (re-run & supersession, P3).

## Phase 1: Setup

- [X] T001 Confirm dev Postgres up, `apps/api/.venv` synced, `apps/web` deps installed

## Phase 2: Foundational (blocking prerequisites)

- [X] T002 Add analysis domain entities (BoardAnalysis, AnalysisGroup, AnalysisEntry, AnalysisStatus, EntryResolution) in apps/api/src/agenith/brainstorm/domain/entities.py
- [X] T003 [P] Add domain errors (BoardEmpty, BoardTooLarge, AnalysisRunning, AnalysisNotApplicable, InvalidModelOutput) in apps/api/src/agenith/brainstorm/domain/errors.py
- [X] T004 Add SQLAlchemy models for the 3 tables per data-model.md in apps/api/src/agenith/brainstorm/infrastructure/models.py
- [X] T005 Alembic migration: brainstorm_analyses/_groups/_entries + partial unique index `(project_id) WHERE status IN ('running','proposed')` in apps/api/migrations/versions/
- [X] T006 Repository methods (create analysis w/ groups+entries, get current/by id, update statuses/resolutions, supersede) in apps/api/src/agenith/brainstorm/infrastructure/repository.py
- [X] T007 [P] Prompt assembly + strict-JSON output validation (all-or-nothing per research D2) in apps/api/src/agenith/brainstorm/domain/analysis_prompt.py

## Phase 3: US1 — Analyze the board and review the proposal (P1)

- [X] T008 [US1] trigger_analysis service: empty/too-large/busy guards, 012 run via start_run/execute path, gateway call, output validation, proposal persistence, supersession of prior proposed, failed-run handling in apps/api/src/agenith/brainstorm/application/trigger_analysis.py
- [X] T009 [US1] review services (get current, get by id) in apps/api/src/agenith/brainstorm/application/review_analysis.py
- [X] T010 [US1] Routes POST /brainstorm/analyses, GET /analyses/current, GET /analyses/{id} per contracts/analysis-api.md in apps/api/src/agenith/brainstorm/api/router.py
- [X] T011 [P] [US1] Tests: trigger happy path creates run+proposal covering every card; artifact+usage recorded in apps/api/tests/brainstorm/test_trigger_analysis.py
- [X] T012 [P] [US1] Tests: board_empty, board_too_large (121 cards), analysis_running (schema race), no_model_configured, provider failure → failed status in apps/api/tests/brainstorm/test_trigger_analysis_guards.py
- [X] T013 [P] [US1] Tests: RBAC — VIEWER cannot trigger; non-member 404; reader can GET current in apps/api/tests/brainstorm/test_analysis_authz.py
- [X] T014 [US1] Web: analysis client (trigger/current/get) in apps/web/src/features/brainstorm/api/analysisClient.ts
- [X] T015 [US1] Web: "Analyze board" action + proposal overlay (groups, per-card justification, loading/error/empty states) in apps/web/src/features/brainstorm/AnalysisOverlay.tsx + Canvas.tsx wiring
- [X] T016 [P] [US1] Web tests: overlay renders proposal, board unchanged until apply in apps/web/tests/brainstorm/AnalysisOverlay.test.tsx
- [X] T017 [P] [US1] i18n: all US1 strings in pt-BR + en-US in apps/web/src/i18n/messages.ts

**Checkpoint US1**: analysis triggers, proposal reviewable, zero board mutation.

## Phase 4: US2 — Apply the proposal as a human decision (P2)

- [X] T018 [US2] rename_group service (proposed-only guard) in apps/api/src/agenith/brainstorm/application/review_analysis.py
- [X] T019 [US2] apply_analysis service: 013 INTERNAL_WRITE check first (blocked stores approval_request_id, writes nothing), create-or-reuse lane case-insensitively via 028 create_lane, assign via 028 assign_card_lane as applying user, skipped for deleted cards, resolutions, idea_classified activity (006) in apps/api/src/agenith/brainstorm/application/apply_analysis.py
- [X] T020 [US2] dismiss_analysis service in apps/api/src/agenith/brainstorm/application/dismiss_analysis.py
- [X] T021 [US2] Routes PATCH groups/{id}, POST apply, POST dismiss in apps/api/src/agenith/brainstorm/api/router.py
- [X] T022 [P] [US2] Tests: full apply, partial apply, rename-then-apply, lane reuse, skipped deleted card in apps/api/tests/brainstorm/test_apply_analysis.py
- [X] T023 [P] [US2] Tests: approval-blocked apply writes nothing then proceeds on approval; capability lost between trigger and apply denies (FR-017); idea activity carries justification+run id in apps/api/tests/brainstorm/test_apply_analysis_policy.py
- [X] T024 [US2] Web: overlay apply flow (accept all / per-card / dismiss, group rename, approval-pending state) in apps/web/src/features/brainstorm/AnalysisOverlay.tsx
- [X] T025 [P] [US2] Web tests: per-card accept/reject wiring, pending-approval rendering in apps/web/tests/brainstorm/AnalysisApply.test.tsx
- [X] T026 [P] [US2] i18n: US2 strings in pt-BR + en-US in apps/web/src/i18n/messages.ts

**Checkpoint US2**: proposal materializes lanes/assignments only via human apply, policy-gated.

## Phase 5: US3 — Re-run and supersession (P3)

- [X] T027 [US3] Tests: re-run supersedes proposed (old→superseded, artifacts intact), superseded apply → analysis_not_applicable, busy only while running in apps/api/tests/brainstorm/test_analysis_supersession.py
- [X] T028 [US3] Web: current-proposal refresh on re-run + superseded/dismissed states in apps/web/src/features/brainstorm/AnalysisOverlay.tsx

## Phase 6: Polish & cross-cutting

- [X] T029 [P] Live validator scripts/validate/check_029_board_analysis.py (quickstart scenarios 1-4, provider stubbed) registered in scripts/validate/run.py
- [X] T030 [P] Update docs/architecture/AGENTS-AND-SKILLS.md (Idea Analyst board-level use) and docs/product/GLOSSARY.md (proposal, supersession)
- [X] T031 Full gates: apps/api pytest + ruff + mypy, apps/web vitest + tsc + eslint, validator 029 against live stack
- [X] T032 Full quickstart.md validation run (all 4 scenarios) against a local environment — scenarios 1/4 live via check_029 (11 checks); 2/3 exercised end-to-end by 13 stubbed-transport integration tests (live happy path needs a real provider key; documented skip)

## Dependencies

- Phase 2 blocks everything; T005 (migration) blocks T006+.
- US1 (T008-T017) blocks US2 (apply needs a proposal) and US3.
- US2's T019 depends on 028 services (already shipped) and 013 (shipped).
- US3 tests only need US1; the web piece (T028) needs T024.

## Parallel opportunities

- T003 ∥ T004 after T002; T007 ∥ T006.
- Within US1: T011/T012/T013 ∥ after T010; T016/T017 ∥ after T015.
- Within US2: T022/T023 ∥ after T021; T025/T026 ∥ after T024.
- T029/T030 ∥ after US2.

## Implementation strategy

MVP = Phase 1-3 (US1): a reviewable, fully traceable proposal with zero write-back is
already shippable value. US2 turns it into structure; US3 is safety for repeated use.
