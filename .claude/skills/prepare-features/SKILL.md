---
name: prepare-features
description: Prepare a range/list of Agenith SpecKit features through Specify, Clarify, Plan, Checklist, Tasks and Analyze, asking the human for unresolved decisions and never implementing.
argument-hint: "[003-017|003,005,010|resume|status]"
disable-model-invocation: true
---

# Agenith — Prepare Features Queue

Input: `$ARGUMENTS`

Examples:

- `/prepare-features 003-017`
- `/prepare-features 003,005,010`
- `/prepare-features status`
- `/prepare-features resume`

This is a sequential **preparation queue**, not an implementation queue.

## Hard boundary

Never implement, converge as an implementation substitute, commit, push, open GitHub issues/PRs, deploy, or perform destructive external writes.

Never block a feature merely because a numerically previous feature is not implemented.

Feature number is roadmap order, not a dependency graph.

## Queue state

Persist resumable local state in:

`.specify/queue-state.json`

Valid states:

- `PENDING`
- `PREPARING`
- `WAITING_HUMAN_ANSWER`
- `READY_FOR_HUMAN_REVIEW`
- `BLOCKED`
- `SKIPPED`

For `status`, only report state.
For `resume`, continue the first non-terminal feature.

## Resolve input

A range such as `003-017` expands inclusively.

A list such as `003,005,010` is accepted.

Resolve each number to exactly one:

`specs/backlog/<NNN>-*.md`

Do not move backlog briefs.

Load:

- `CLAUDE.md`
- `.specify/memory/constitution.md`
- `docs/product/PRD.md`
- `specs/FEATURE-DEPENDENCIES.yaml`
- relevant ADRs/specs

## Dependency policy

Read dependencies from `specs/FEATURE-DEPENDENCIES.yaml`.

### Design dependency

A predecessor does **not** need implementation.

Continue when its design is sufficiently defined to support the downstream plan, normally via relevant Spec/Plan/Data Model/Contracts/Tasks plus no known unresolved CRITICAL/HIGH Analyze issue.

If final human review of the predecessor has not happened, record:

`PROVISIONAL_DESIGN_DEPENDENCY`

and continue.

The downstream feature must later be revalidated if upstream human review materially changes requirements, public contracts, data semantics, RBAC/security behavior or architecture.

### Implementation dependency

Block only when preparation genuinely requires observed/runtime implementation behavior that cannot safely be designed from artifacts.

This must have a concrete documented reason.

Do not invent implementation dependencies to serialize the roadmap.

### Missing dependency

If a design dependency outside the requested queue is not sufficiently prepared, mark only affected features blocked and continue with unrelated eligible features.

## Execution order

Topologically order requested features from the dependency map.

When several are eligible, prefer numeric order.

Use one active SpecKit feature at a time in this working tree.

SpecKit's active-feature state is not the same as implementation status.

## For each eligible feature

Set `PREPARING`.

Use the actual SpecKit invocation exposed by this repository for:

1. Specify
2. Clarify
3. Plan
4. Checklist
5. Tasks
6. Analyze

Do not assume command spelling if the installed integration differs.

### Specify

Use the matching backlog brief.

Define what/why, preserve PRD/Constitution, and do not invent requirements.

### Clarify

Answer automatically only when authoritative project documentation explicitly decides the issue.

Ask the human when a new decision affects:

- product behavior/business rule;
- authentication/authorization/RBAC;
- privacy/security;
- tenant/project isolation;
- significant data semantics;
- infrastructure/provider strategy;
- architecture/ADR;
- destructive/external side effects.

When asking:

1. mark `WAITING_HUMAN_ANSWER`;
2. state feature number/name;
3. ask only currently blocking questions;
4. explain impact;
5. give options;
6. recommend an option when useful.

After the human answers in the same session, incorporate the answer and **continue automatically**. The user must not need to invoke the queue again.

### Plan

Generate appropriate technical artifacts using the approved Agenith architecture.

Do not require upstream implementation for a design dependency.

Ask before accepting a new ADR-level architectural change.

### Checklist

Treat failures as source-artifact defects and correct the source.

### Tasks

Generate implementation tasks from Spec + Plan, including required tests/cross-cutting concerns.

Do not implement them.

### Analyze

Check consistency across Spec ↔ Plan ↔ design artifacts ↔ Tasks.

Resolve CRITICAL/HIGH findings from approved information. Ask the human if resolution requires a new decision.

Do not downgrade findings to finish the queue.

## Complete feature

When preparation is complete with no unresolved CRITICAL/HIGH finding:

mark `READY_FOR_HUMAN_REVIEW`;

record:

- provisional dependencies;
- assumptions;
- files changed/generated;
- downstream invalidation risks;

then automatically continue to the next eligible feature.

Do not stop just to ask the user to type `/prepare-feature` again.

## Final report

After all possible requested features:

### Queue requested
### Ready for human review
### Blocked/skipped
### Human decisions made
### Provisional dependencies
### Recommended human-review order
### Revalidation map
### Confirmation that no feature was implemented

End exactly:

**STATUS: PREPARATION QUEUE COMPLETE — HUMAN REVIEW REQUIRED**
