# Agenith — SpecKit Feature Workflow

## Purpose

From feature `002` onward, Agenith uses one repeatable preparation workflow before implementation.

The official entry point is:

```text
/prepare-feature <feature>
```

Examples:

```text
/prepare-feature 002
/prepare-feature 002-identity-authentication
```

## Lifecycle

```text
Backlog brief
   ↓
Specify
   ↓
Clarify
   ↓
Plan
   ↓
Checklist
   ↓
Tasks
   ↓
Analyze
   ↓
HUMAN REVIEW
   ↓
Implement
   ↓
Converge
```

`/prepare-feature` owns only the stages through `Analyze`.

It MUST stop before implementation.

## Backlog rule

Files under `specs/backlog/` are feature briefs.

They are not moved into the active feature directory manually.

The SpecKit Specify step materializes the active feature under `specs/<feature>/`.

## Clarification rule

A question may be resolved automatically only when its answer is already explicit in authoritative Agenith documentation.

New product, security, RBAC, privacy, tenant-isolation, infrastructure, or architecture decisions require human input.

## Human gate

Implementation begins only after a human has reviewed at least:

- `spec.md`;
- `plan.md`;
- `data-model.md` when present;
- `contracts/` when present;
- `tasks.md`;
- checklist results;
- Analyze results.

## One active dependent feature at a time

For the foundational sequence, prefer serial execution:

```text
001 → 002 → 003 → 004 → ...
```

Parallel feature preparation is allowed only when dependencies are demonstrably independent and separate Git branches/worktrees are used.

## After approval

Run the implementation step explicitly:

```text
/speckit.implement
```

Then verify convergence:

```text
/speckit.converge
```

Do not bake either command into `/prepare-feature`.
