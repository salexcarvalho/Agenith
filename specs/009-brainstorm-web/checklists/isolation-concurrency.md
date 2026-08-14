# Cross-Project Isolation, Concurrency & Comment-Reuse Checklist: Brainstorm Web

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions —
cross-Project reference isolation for cards/edges (Constitution IV), concurrency-resolution
precision (FR-009), and the comment-reuse design (no parallel comment store) staying unambiguous.
**Created**: 2026-08-13
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Cross-Project Reference Isolation

- [x] CHK001 Does FR-003 specify enforcement point precisely enough (server-side, application layer) to be testable, not just "must be restricted"? [Measurability, Spec §FR-003]
- [x] CHK002 Does FR-007 cover both directions of an edge (`from_card_id` and `to_card_id`), not just one? [Completeness, Spec §FR-007]
- [x] CHK003 Does the spec address what happens if a card's referenced Idea's Project changes (Ideas are not currently transferable per 006 — is this assumption stated anywhere, or silently relied upon)? [Gap, Assumption]

## Concurrency Resolution Precision

- [x] CHK004 Is FR-009's per-card vs. whole-canvas scope now unambiguous after the clarify-loop rewrite? [Clarity, Spec §FR-009]
- [x] CHK005 Does the spec define what "deterministically" means operationally (timestamp comparison), avoiding a vague adjective? [Clarity, Spec §FR-009]
- [x] CHK006 Is the behavior specified when two updates to the same card carry identical timestamps (tie-break rule)? [Edge Case, Gap]

## Comment/History Reuse Consistency

- [x] CHK007 Do FR-013 and the Assumptions section agree with each other (no card-level comment storage implied anywhere else in the spec)? [Consistency, Spec §FR-013]
- [x] CHK008 Does the Key Entities section avoid listing comment/history fields directly on BrainstormCard, which would contradict FR-013's reuse design? [Consistency, Spec §Key Entities]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
