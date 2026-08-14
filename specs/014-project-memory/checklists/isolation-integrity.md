# Structural Isolation, Grant Revocation & Expiry-Uniformity Checklist: Project Memory

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — structural
cross-project isolation (Constitution IV), immediate grant revocation, and uniform expiry/deletion
enforcement across same-Project and grant-mediated retrieval paths.
**Created**: 2026-08-14
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Structural Isolation

- [x] CHK001 Does FR-005 specify the enforcement mechanism (no code path exists) precisely enough to be testable via code-structure inspection, not just behaviorally? [Measurability, Spec §FR-005, data-model.md]
- [x] CHK002 Does FR-013 (write isolation) receive equally precise treatment to FR-005 (read isolation), or is write-side isolation comparatively under-specified? [Consistency, Spec §FR-005, §FR-013]

## Grant Revocation Immediacy

- [x] CHK003 Does FR-008's "no grace period" get a concrete verification mechanism (immediate query-time check against `revoked_at`) rather than being only an aspirational statement? [Measurability, Spec §FR-008, data-model.md]
- [x] CHK004 Does the spec address whether an in-progress run that began reading cross-project memory before a grant was revoked mid-read should complete with stale access or be cut off — or is this scenario simply not reachable given the feature's synchronous read model (012's Decision 2)? [Gap, Edge Case]

## Expiry/Deletion Uniformity

- [x] CHK005 Does FR-011 explicitly state that expiry applies to BOTH same-Project and grant-mediated retrieval, not leaving the cross-project case to inference? [Coverage, Spec §FR-011, User Story 4 scenario 3]
- [x] CHK006 Is the distinction between "expired" (age-based, policy-driven) and "deleted" (explicit action) clear enough that a reader wouldn't conflate the two enforcement paths as needing separate, possibly inconsistent, implementations? [Clarity, Spec §FR-011, §FR-012]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
