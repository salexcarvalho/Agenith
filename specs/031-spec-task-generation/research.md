# Research — Spec Task Generation (031)

## Decision 1: The plan lives in the tasks module; task_spec_refs gains its target column

**Decision**: `task_plans` + `task_plan_entries` in the tasks module. 007's
`task_spec_refs` — deliberately inert until now (no target column) — gains a nullable
`specification_id` FK to `idea_specifications` via an additive migration; apply writes
one ref row per created task.

**Rationale**: 007 named this exact extensibility point ("Inert Spec-link… FR-015");
using it is the designed path. The output of a plan is Tasks, so the tasks module owns
the aggregate; the ideas module stays a read-only dependency (current spec lookup).

**Alternatives considered**: JSONB link on tasks (invisible to FK integrity); linking to
the idea instead of the spec version (loses which version the plan derived from).

## Decision 2: Generation mirrors 029/030 exactly

One gateway call (Task Writing Assistant), strict JSON array
`[{title, description, priority}]`, all-or-nothing validation (≥1 entry, non-empty
title/description, priority ∈ {LOW, MEDIUM, HIGH} or null), busy + one-applicable
enforced by a partial unique index on `(specification_id) WHERE status IN
('generating','proposed')`. Third instance of the pattern; nothing new to decide.

## Decision 3: Apply is atomic through 007's create_task, in one transaction

**Decision**: `apply_task_plan` runs 013's INTERNAL_WRITE check once (poll-on-read
re-drive, sixth consumer), validates board/column up front, then creates every kept
entry via 007's `create_task` service with reporter = applying user, writes the spec
ref per task, marks entries with their created task id, flips the plan to `applied` —
all in one transaction. Any failure (column vanished mid-way) rolls back everything
(FR-008), unlike 029's per-card skip: tasks are one batch decision, not per-item
resolutions.

**Rationale**: FR-008 demands atomicity; 007's service keeps board invariants
(fractional ranks, column membership) in one place.

## Decision 4: Priorities map to the existing task priority vocabulary

007 stores `priority` as a free string; existing UI uses LOW/MEDIUM/HIGH. The validator
constrains the model to that vocabulary (or null) rather than inventing a new enum.
