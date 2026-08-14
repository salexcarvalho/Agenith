# Concurrency, Ordering & Scope-Boundary Checklist: Boards & Tasks

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions —
concurrency-safe ordering (FR-009), WIP-limit/cycle-detection edge cases, and the structural-hooks
scope boundary against 008/015/016.
**Created**: 2026-08-13
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[x]` means the
reviewer determined the requirements-quality criterion is satisfied, not that implementation is
complete.

## Concurrency & Ordering

- [x] CHK001 Is FR-009's "resolved without data loss" specific enough to distinguish "reconciled" from "rejected" as the actual behavior for a losing concurrent request, or does the spec leave both interpretations open when only one is actually intended? [Measurability, Ambiguity, Spec §FR-009]
- [x] CHK002 Does the spec define what a client should do after receiving a rejected/stale concurrent move (retry with fresh state vs. surfaced as a user-facing error), or is this left entirely to plan-level/implementation detail? [Gap, Spec §FR-009]
- [x] CHK003 Is the WIP-limit check (FR-008) specified as evaluated atomically with the move itself (no race between check and commit), or could a reader assume a check-then-act pattern vulnerable to the same race FR-009 is meant to prevent? [Consistency, Ambiguity, Spec §FR-008, §FR-009]

## WIP-Limit & Dependency-Cycle Edge Cases

- [x] CHK004 Does the spec address what happens when a WIP limit is *lowered* below the current count of Tasks already in that column (e.g., limit set to 1 when 3 Tasks are already there) — are the existing 3 Tasks left alone, or is some correction forced? [Gap, Edge Case]
- [x] CHK005 Does FR-012's cycle rejection cover only direct two-node cycles (A blocks B, B blocks A) or the general case of any-length cycles (A blocks B, B blocks C, C blocks A) — is "cycle" precise enough to know the full scope intended? [Clarity, Spec §FR-012]
- [ ] CHK006 Is there a requirement addressing what happens when a Task involved in a dependency is deleted (if Task deletion exists at all in this feature — the spec does not mention Task deletion, only archival/completion via column movement)? [Gap, Coverage]

## Structural-Hooks Scope Boundary (008/015/016)

- [ ] CHK007 Does FR-015 avoid over-specifying what 008/015/016 will eventually store in the structural ref tables, consistent with 006's FR-015 restraint for `IdeaValidationArtifact`? [Consistency, Spec §FR-015]
- [ ] CHK008 Is FR-016's "evolvable to Epic/Story/Feature/Bug/Subtask" requirement testable as written, or does "without redesigning authorization or integrations" need a more concrete acceptance signal (e.g., "task_type is a single enum/varchar column, not encoded in a way that would require a new table")? [Measurability, Spec §FR-016]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
- CHK001-CHK005 resolved via spec.md edits (FR-008, FR-009, FR-012 rewrites — atomicity,
  reject-not-reconcile behavior, WIP-limit-lowering no-correction rule, any-length cycle scope).
- CHK006-CHK008 remain unchecked — genuine open items (Task-deletion-with-dependency gap,
  structural-hooks restraint recheck, FR-016 measurability) deferred to human review.
