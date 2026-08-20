# Implementation Plan: AI Board Analysis

**Branch**: `029-ai-board-analysis` | **Date**: 2026-08-20 | **Spec**: [spec.md](spec.md)

## Summary

The Idea Analyst reads the whole brainstorm board in one gateway call and produces a
persisted, reviewable classification proposal (three editable triage groups, per-card
justification), traceable as a normal Agent Run. A human applies it — wholesale or
card-by-card — which materializes lanes and assignments through 028's own services,
gated by 013's INTERNAL_WRITE policy check. The AI never mutates the board; at most one
applicable proposal exists per project, enforced by a partial unique index.

## Technical Context

**Language/Version**: Python 3.13 (FastAPI), TypeScript/React 19 (web)
**Primary Dependencies**: existing modules only — 009/028 brainstorm, 012 agents/runs,
011 gateway, 013 approvals, 006 idea activity; no new external dependency
**Storage**: PostgreSQL via Alembic migration (3 new tables, 1 partial unique index)
**Testing**: pytest (contract/integration per module convention), vitest for web,
`scripts/validate/check_029` for live quickstart scenarios
**Target Platform**: web (API + React); mobile read-only unaffected
**Performance Goals**: SC-001 — complete proposal for 50 cards < 2 min end-to-end
**Constraints**: single synchronous gateway call (012's execution model); 120-card cap
(research D3); strict-JSON model output validated all-or-nothing (research D2)
**Scale/Scope**: 5 new API routes, 1 migration, ~4 application services, board overlay UI

## Constitution Check

- **II/III (humans decide, HITL primitive)**: the proposal is inert; only a human apply
  writes, and 013 gates it as INTERNAL_WRITE. PASS
- **VII (no vendor coupling)**: analysis goes through 011's gateway/adapters; prompt
  and validation live in domain/application. PASS
- **VIII/IX (governed AI, controlled agents)**: reuses the catalog'd Idea Analyst; no
  new agent, no user-defined agents. PASS
- **X (migration-first)**: Alembic migration for the three tables + index. PASS
- **XII (auditability)**: run artifacts + usage records + `idea_classified` activity +
  applied_by/approval_request_id columns. PASS
- **XIII (i18n)**: FR-018; all new strings in both locales. PASS
- **XVI (quality gates)**: contract + integration + live validator before completion. PASS

No violations; Complexity Tracking stays empty.

## Project Structure

```
apps/api/src/agenith/brainstorm/
├── domain/entities.py            # +BoardAnalysis, AnalysisGroup, AnalysisEntry, states
├── domain/errors.py              # +BoardEmpty, BoardTooLarge, AnalysisRunning,
│                                 #  AnalysisNotApplicable, InvalidModelOutput
├── domain/analysis_prompt.py     # prompt assembly + strict-JSON output validation
├── application/trigger_analysis.py   # cap/empty/busy checks → start 012 run →
│                                     # gateway call → validate → persist proposal
├── application/review_analysis.py    # get current/by-id, rename group
├── application/apply_analysis.py     # 013 check → materialize via 028 services →
│                                     # resolutions, skips, idea activity
├── application/dismiss_analysis.py
├── infrastructure/models.py      # +3 tables (data-model.md)
├── infrastructure/repository.py  # +analysis persistence/queries
└── api/router.py                 # +5 routes (contracts/analysis-api.md)

apps/api/migrations/versions/     # +brainstorm analysis tables
apps/api/tests/brainstorm/        # +test_trigger_analysis, test_apply_analysis,
                                  #  test_supersession, test_authz_analysis
apps/web/src/features/brainstorm/ # +AnalysisOverlay.tsx, analysis client, board action
apps/web/tests/brainstorm/        # +overlay behavior tests
scripts/validate/check_029_board_analysis.py
specs/029-ai-board-analysis/      # this directory
```

**Structure Decision**: everything lives in the existing brainstorm module — the
proposal is board structure-in-waiting, and 028's services are its only write path.
The 012 run is consumed via its application services, not duplicated.

## Complexity Tracking

*(empty — no constitutional deviations)*
