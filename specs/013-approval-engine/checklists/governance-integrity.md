# Policy-Floor, Self-Approval & Blocking-Semantics Checklist: Approval Engine

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — the
DESTRUCTIVE/SECURITY_SENSITIVE hard floor (Constitution XI), self-approval independence
(Constitution III), and precise blocking semantics across autonomy levels.
**Created**: 2026-08-14
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Policy-Floor Enforcement

- [x] CHK001 Does FR-003 specify the enforcement point (configuration write time) precisely enough to be testable, distinct from a resolution-time-only check that could be bypassed by a stale read? [Measurability, Spec §FR-003]
- [x] CHK002 Does FR-004's default table cover all 6 risk classes explicitly, leaving no risk class's default undefined? [Completeness, Spec §FR-004]

## Self-Approval Independence

- [x] CHK003 Does FR-008 specify what "same actor" is compared against precisely enough (initiating_actor_id vs. approver_id) to be unambiguous? [Measurability, Spec §FR-008, data-model.md]
- [x] CHK004 Does the spec address whether a PROJECT_MANAGER who is ALSO the only eligible approver for their own initiated action creates a deadlock (no one else can approve), or is this covered by the Edge Cases' "Project always has at least one PROJECT_MANAGER" reasoning being insufficient when there's only one and they're disqualified? [Gap, Edge Case]

## Blocking-Semantics Precision

- [x] CHK005 Does FR-005 distinguish all four outcomes unambiguously, including the READ_ONLY vs. HUMAN_REQUIRED distinction (unconditional block vs. approvable block) that could otherwise be conflated? [Clarity, Spec §FR-005, User Story 2 scenarios 3-4]
- [x] CHK006 Does FR-006 make the blocking guarantee testable (no path for the caller to proceed without a terminal decision), not just declarative? [Measurability, Spec §FR-006, SC-002]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
