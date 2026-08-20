# Implementation Plan: Idea Specification

**Branch**: `030-idea-specification` | **Date**: 2026-08-20 | **Spec**: [spec.md](spec.md)

## Summary
A versioned, sectioned Specification attached to an Idea: AI drafts it (Project Planner,
one strict-JSON gateway call, all-or-nothing), a human edits and approves it; approval
is 013-gated, supersedes the prior current version and drives the Idea's
APPROVED→PLANNED transition through 006's state machine. Approved versions are
immutable. Fourth consumer of the poll-on-read approval pattern; second consumer of
029's busy/supersession discipline — both enforced by partial unique indexes.

## Technical Context
**Language**: Python 3.13 / React 19 · **Deps**: existing modules only (006, 011, 012, 013)
**Storage**: 1 table + 3 constraints (data-model.md), Alembic migration
**Testing**: pytest + vitest + check_030 live validator
**Performance**: SC-001 draft < 2 min · **Scale**: 6 routes, 4 services, 1 web tab

## Constitution Check
II/III (human approves; AI never) PASS · VII (gateway only) PASS · VIII/IX (catalog'd
Project Planner, no new agent) PASS · X (migration-first) PASS · XII (run + approver +
activity) PASS · XIII (i18n) PASS · XVI (gates) PASS. No violations.

## Project Structure
```
apps/api/src/agenith/ideas/
├── domain/entities.py                 # +SpecificationVersion, statuses, SECTION_KEYS
├── domain/errors.py                   # +IdeaNotApproved, DraftRunning, SpecificationImmutable, …
├── domain/specification_prompt.py     # prompt + strict-JSON 9-section validation
├── application/draft_specification.py # guards → run → validate → persist v(n)
├── application/edit_specification.py  # section PATCH (draft-only)
├── application/approve_specification.py # 013 gate → supersede → current → idea PLANNED
├── application/discard_specification.py
├── infrastructure/models.py           # +IdeaSpecificationModel
├── infrastructure/repository.py       # +version queries/updates
└── api/router.py                      # +6 routes
apps/api/migrations/versions/0023_idea_specifications.py
apps/api/tests/ideas/test_specification_*.py
apps/web/src/features/ideas/SpecificationTab.tsx (+ client, + IdeaDetail wiring)
scripts/validate/check_030_idea_specification.py
```

**Structure Decision**: ideas module owns it (the artifact is the Idea's plan; the
lifecycle transition it drives lives there). 015 remains untouched.

## Complexity Tracking
*(empty)*
