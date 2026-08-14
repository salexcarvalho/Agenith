# Agenith — SpecKit Preparation Queue

## Purpose

Keep specification/planning ahead of implementation while preserving dependency safety.

Primary command:

```text
/prepare-features 003-017
```

For every eligible feature the queue performs:

```text
Specify → Clarify → Plan → Checklist → Tasks → Analyze
```

and marks it:

```text
READY FOR HUMAN REVIEW
```

It does not implement.

## Dependency model

Feature numbering is not a dependency graph.

### Design dependency

Requires sufficiently defined upstream design, not upstream implementation.

A downstream feature may be prepared using a provisional upstream design before final human review.

If the upstream design changes materially later, downstream features must be revalidated.

### Implementation dependency

Used only when preparation truly requires observed runtime/implemented behavior. It must have a concrete reason and should be rare.

## Interaction

The queue may ask clarification questions.

After the human answers, it resumes the current feature and continues the remaining queue automatically.

Useful commands:

```text
/prepare-features 003-017
/prepare-features status
/prepare-features resume
```

Queue state is stored locally in:

```text
.specify/queue-state.json
```

## Concurrency

The queue is sequential in one working tree.

For true parallel feature preparation, use separate worktrees and only for dependency-independent features.

## Human review

After queue completion, review features in dependency order.

If an upstream review changes requirements, contracts, data semantics, RBAC/security or architecture, revalidate affected downstream features before implementation.
