# Implementation Plan: Brainstorm Workspace

**Branch**: `028-brainstorm-workspace` | **Date**: 2026-08-16 | **Spec**: [spec.md](./spec.md)

## Summary

Adds a `BrainstormLane` entity (named, orderable, board-scoped group) and an optional
`lane_id` on `BrainstormCard`, so cards can be grouped into user-managed lanes instead
of floating on an unstructured x/y canvas. Lane CRUD/reorder reuses the existing
`BRAINSTORM_EDGE_MANAGE` capability (canvas-structure tier, same tier that already
governs edges); card-to-lane assignment reuses the existing `BRAINSTORM_CARD_EDIT`
capability (same tier that already governs moving a card). No interaction with the
Idea lifecycle state machine (006) — lanes are purely a Brainstorm-board
organizational layer. One additive migration (new table + one nullable FK column).

## Technical Context

**Language/Version**: Python 3.11 (FastAPI backend), TypeScript/React 19 (web) — unchanged stack

**Primary Dependencies**: None new on the backend. Frontend already gained
`@phosphor-icons/react` in the prior redesign pass — reused for lane UI icons, no new
dependency.

**Storage**: PostgreSQL — 1 new table (`brainstorm_lanes`), 1 new nullable column
(`brainstorm_cards.lane_id`)

**Testing**: pytest (backend), Vitest (web)

**Target Platform**: Web (mobile Brainstorm canvas editing is already out of scope
per feature 009/018's established precedent — unaffected here)

**Project Type**: Web app within the existing modular monolith; extends the existing
`brainstorm` module, no new module boundary

**Constraints**: FR-008/FR-010 — lanes MUST NOT touch the Idea lifecycle state
machine (006) and MUST NOT introduce a new RBAC capability

**Scale/Scope**: 5 new backend routes (create/rename/reorder/delete lane, assign
card-to-lane), 1 new domain entity, 1 migration, ~4 new frontend files + edits to
`Canvas.tsx`/`Card.tsx`/`brainstorm.css` from the prior redesign pass

## Constitution Check

- **I. Spec-Driven Development** — PASS. spec.md (028) precedes this plan and any
  implementation.
- **II. Humans own project decisions** — PASS. Lanes are entirely user-defined and
  user-managed; nothing in this feature makes an automated decision.
- **III. Human-in-the-loop is a domain primitive** — PASS/N-A. No approval-gated
  action exists in this feature; explicitly confirmed not to touch the Idea
  lifecycle's own human-approval boundaries (FR-008).
- **IV. Tenant and project isolation** — PASS. A Lane belongs to exactly one canvas,
  which belongs to exactly one Project (existing 1:1 invariant from 009); every route
  re-derives the canvas from `project_id` and checks membership exactly like existing
  card/edge routes.
- **VII. Domain rules do not depend on vendors** — PASS. Lane entity/state logic is
  framework-free (mirrors `BrainstormCard`/`BrainstormEdge` dataclasses).
- **X. Data changes are migration-first** — PASS. New table + nullable column ship
  as one additive Alembic migration before any application code depends on them.
- **XI. Security by default** — PASS. No new unauthenticated surface; 404
  non-enumeration convention (009) is reused for all new routes.
- **XII. Auditability and traceability** — PASS, no new audit event needed. The
  Brainstorm module's own established precedent (009 data-model.md: card/edge
  mutations are "a reversible spatial arrangement action, not a governed lifecycle
  transition") already excludes canvas-organizational actions from the audit trail
  that governs membership/project/approval actions elsewhere. Lanes are the same
  class of action as the cards/edges they already don't audit — consistent, not a
  new gap.
- **XIII. Internationalization** — PASS. All new strings ship with `en-US` + `pt-BR`
  (FR-011).
- **XIV. Accessible light/dark UI** — PASS. New lane UI reuses the `ui/` component
  set and `var(--color-*)` tokens delivered in the prior redesign pass — no new
  hardcoded styling.
- **XVI. Quality gates** — PASS. RBAC negative-path tests planned (no capability,
  non-member, cross-canvas lane/card) mirroring existing card/edge route tests.
- **XVII. Backward-compatible public contracts** — PASS. `lane_id` is a new,
  nullable, additive field on the existing card response; existing clients ignoring
  it keep working unchanged. `GET .../canvas` response gains an additive `lanes`
  array.

No violations.

## Project Structure

```text
specs/028-brainstorm-workspace/
├── plan.md / research.md / data-model.md / quickstart.md / contracts/ / tasks.md

apps/api/src/agenith/brainstorm/
├── domain/
│   ├── entities.py          # + BrainstormLane dataclass
│   └── errors.py            # + LaneNotFound, LaneHasCards, CrossCanvasLane
├── application/
│   ├── create_lane.py       # new
│   ├── rename_lane.py       # new — rename and/or reorder via `position` (reuses tasks/domain/ordering.rank_between)
│   ├── delete_lane.py       # new — blocked while non-empty (mirrors 007 delete_column)
│   └── assign_card_lane.py  # new — sets/clears BrainstormCard.lane_id
├── infrastructure/
│   ├── models.py            # + BrainstormLaneModel, BrainstormCardModel.lane_id FK
│   └── repository.py        # + lane CRUD, count_cards_in_lane, list_lanes_for_canvas
└── api/router.py            # + 5 routes (below)

apps/api/migrations/versions/
└── 0021_brainstorm_lanes.py # new table + nullable FK column

apps/web/src/features/brainstorm/
├── api/brainstormClient.ts  # + LaneDto, createLane/renameLane(…, position)/deleteLane/assignCardLane; CardDto.lane_id, CanvasDto.lanes (no separate reorderLanes — reorder via renameLane position)
├── Canvas.tsx                # renders lanes as containers; "unassigned" default group
├── Card.tsx                  # lane-assignment control (existing drag stays position-only within a lane's area)
├── Lane.tsx                  # new — one lane container + rename/delete/reorder controls
└── brainstorm.css            # + lane layout rules (extends the prior redesign's canvas styling)

apps/web/src/i18n/messages.ts # + lane strings, en-US + pt-BR
```

**Structure Decision**: Extends the existing `brainstorm` module (owner of this data)
and its existing frontend feature folder — no new module boundary, matching how 027
extended `memberships`/`projects` rather than creating new modules.

## Complexity Tracking

*No Constitution violations — table omitted.*
