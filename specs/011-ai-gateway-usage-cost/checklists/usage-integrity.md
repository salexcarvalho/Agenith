# Usage-Record Timing, Immutability & Cost-Labeling Checklist: AI Gateway, Usage & Cost

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — precise
usage-record creation timing (Constitution XII), record immutability (FR-014), and unambiguous
cost-estimate labeling (backlog acceptance baseline).
**Created**: 2026-08-13
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Usage-Record Timing Precision

- [x] CHK001 Does the spec draw a precise, testable line between "rejected before reaching a provider" (no record) and "reached a provider" (record required), rather than leaving "reaching a provider" as a vague boundary? [Measurability, Spec §FR-006, §FR-007]
- [x] CHK002 Does the spec address the case where a request is dispatched but the connection fails before any response (mid-flight failure), confirming which side of the FR-006/FR-007 boundary it falls on? [Edge Case, Spec §Edge Cases]
- [x] CHK003 Is "completed invocation" (User Story 2) defined precisely enough to distinguish it from "in-progress streaming invocation" — does a usage record get created once per stream (at stream end) or could an ambiguous reading suggest per-chunk? [Ambiguity, Spec §FR-001, §FR-006]

## Immutability

- [x] CHK004 Does FR-014 state immutability as a MUST with a clear scope (captured metrics fields), avoiding ambiguity about whether metadata like dashboard-display formatting counts as a "field"? [Clarity, Spec §FR-014]
- [x] CHK005 Does SC-005 provide an objectively verifiable test condition (absence of an update path) rather than a subjective one? [Measurability, Spec §SC-005]

## Cost-Estimate Labeling & Zero-vs-Unavailable Distinction

- [x] CHK006 Does FR-009 unambiguously distinguish "no pricing configured" from "priced at zero," with a concrete mechanism (nullable field) rather than a convention that could be silently violated? [Clarity, Spec §FR-009, data-model.md]
- [x] CHK007 Does FR-010's "every user-facing display" cover both the dashboard (User Story 4) AND the raw usage-record API response (User Story 2), not just one surface? [Coverage, Spec §FR-010]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
