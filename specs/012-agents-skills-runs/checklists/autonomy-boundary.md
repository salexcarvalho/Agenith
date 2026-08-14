# Write-Boundary, Delegation-Permission & Memory-Isolation Checklist: Agents, Skills & Runs

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — the
structural READ/GENERATE-only boundary (Constitution II/III/IX), Orchestrator delegation never
escalating permissions (PRD §13), and per-Project memory isolation (PRD §16).
**Created**: 2026-08-13
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Write-Boundary Enforcement

- [x] CHK001 Does FR-014 specify the enforcement mechanism (structural absence of write capability) precisely enough to be testable, not just "must not write" as an aspiration? [Measurability, Spec §FR-014]
- [x] CHK002 Does FR-015 cover every surface where agent output could be mistaken for an applied action (API response shape, UI presentation), not just one? [Coverage, Spec §FR-015]
- [x] CHK003 Does the spec address what happens if a future skill within the same fixed catalog is later assigned a higher risk class — is it explicit that this feature's FR-014 boundary would need to be revisited (not silently reinterpreted) before that could happen? [Gap, Assumption]

## Delegation Permission Boundary

- [x] CHK004 Does FR-012 state the "no additional permissions" guarantee in a way that is verifiable (same requester context passed through), not just declared? [Measurability, Spec §FR-012]
- [x] CHK005 Does User Story 3 scenario 2 cover the case where the Orchestrator itself has broader catalog visibility than the requester's enabled agents — is it clear the Orchestrator cannot delegate to something the requester couldn't otherwise use? [Consistency, Spec §FR-013, User Story 3 scenario 3]

## Memory Isolation

- [x] CHK006 Is FR-016's cross-project isolation stated as structural (no read path exists) rather than policy-checked, consistent with this feature's other structural-enforcement choices? [Consistency, Spec §FR-016, Clarifications]
- [x] CHK007 Does the spec distinguish "this feature has no cross-project authorization mechanism" from "cross-project authorization is denied" — the former (no path exists) is a stronger and different claim than the latter (a path exists but is blocked), and User Story 4 scenario 3 should make clear which one applies. [Clarity, Spec §User Story 4 scenario 3]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
