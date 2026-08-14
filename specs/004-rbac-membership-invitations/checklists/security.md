# Human Approval Gate, Fail-Closed RBAC & Invitation Lifecycle Checklist: RBAC, Membership & Invitations

**Purpose**: Validate requirements quality for the highest-risk dimensions of this feature —
human-approval-gate integrity (Constitution III), fail-closed capability checks, invitation
lifecycle edge cases (expiry vs approval, membership re-verification at acceptance), and the
last-owner guard (FR-003).
**Created**: 2026-08-13
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[x]` means the
reviewer determined the requirements-quality criterion is satisfied, not that implementation is
complete.

## Human Approval Gate Integrity (Constitution III)

- [ ] CHK001 Does the spec define every path by which Project access could become effective, and confirm each one passes through explicit PROJECT_MANAGER approval — or could a reader miss an implicit access-granting path (e.g., direct role assignment via User Story 1) that bypasses the invitation/approval flow entirely? [Completeness, Spec §US1, §FR-010]
- [x] CHK002 Is "approval alone MUST NOT grant Project access — access is granted only on acceptance" (FR-010) precise enough to prevent an implementation from treating approval and acceptance as a single atomic step? [Clarity, Spec §FR-010]
- [ ] CHK003 Does the spec distinguish "direct role assignment by an Organization/Workspace/Project authority" (User Story 1, no invitation involved) from "invitation-mediated access" (Stories 2-4) clearly enough that a reader understands the approval gate applies specifically to invitations, not to every membership change? [Clarity, Ambiguity, Spec §US1 vs §US2-4]
- [ ] CHK004 Is it specified whether a PROJECT_MANAGER can approve their own proposed invitation (self-approval), or is this silently assumed to be disallowed/allowed? [Gap, Spec §FR-008]

## Fail-Closed Capability Checks

- [ ] CHK005 Is "MUST deny any capability not explicitly granted" (FR-004) specific enough to be tested — does the spec commit to a concrete default-deny mechanism description, or leave "explicitly granted" open to interpretation about what counts as explicit? [Measurability, Spec §FR-004]
- [ ] CHK006 Does the spec define capability requirements for every (tenancy level × role) combination named in FR-001, or only for the subset exercised by the acceptance scenarios (e.g., are Workspace ADMIN's capabilities as fully specified as Organization OWNER's)? [Coverage, Spec §FR-001, §FR-004]
- [x] CHK007 Is the relationship between the `approver` capability flag (Key Entities) and the PROJECT_MANAGER-only approval restriction (FR-008) free of contradiction — could a reader conclude the flag grants approval rights independent of role, conflicting with FR-008's "only a PROJECT_MANAGER"? [Consistency, Ambiguity, Spec §FR-001, §FR-008, Key Entities]

## Invitation Lifecycle Edge Cases

- [x] CHK008 Does the spec fully resolve the interaction between expiry and approval — is it unambiguous that an *approved* invitation still expires if not accepted in time (not just *pending* ones)? [Clarity, Spec §FR-014, §US5 scenario 4]
- [x] CHK009 Is the re-verification requirement at acceptance time (FR-013) specific about exactly which membership path is re-checked — Organization membership only, or does it also need to re-verify the inviter's/approver's continued authority at acceptance time? [Clarity, Ambiguity, Spec §FR-013]
- [ ] CHK010 Does the spec define what happens if the target Project itself is archived (003's archival mechanic) between invitation proposal and acceptance? [Gap, Coverage]
- [ ] CHK011 Is the invitation expiry window's duration treated consistently as a non-product-decision (Assumptions) throughout the spec, or does any Functional Requirement imply a specific duration that would contradict the Assumptions section's "plan-level detail" framing? [Consistency, Spec §Assumptions, §FR-014]
- [ ] CHK012 Does the spec address what happens to a *pending* (not yet approved) invitation when the proposing member's own invite capability is later revoked before a PM decides? [Gap, Edge Case]

## Last-Owner Guard (FR-003)

- [x] CHK013 Is "actions that would remove the last OWNER MUST be rejected" (FR-003) scoped clearly enough to cover every removal path — role downgrade, membership removal, and (if applicable) account deletion — or does it read as covering only explicit role-change actions? [Coverage, Clarity, Spec §FR-003]
- [x] CHK014 Does the spec define the expected error/response behavior when a last-owner-guard rejection occurs (distinguishable from a generic authorization denial), or is this left entirely to plan-level detail? [Gap, Measurability, Spec §FR-003]
- [x] CHK015 Is the last-owner guard's scope explicitly limited to Organization OWNER (per FR-003's wording), or could a reader reasonably infer an equivalent guard is required for Workspace OWNER or Project PROJECT_MANAGER, which the spec does not actually require? [Ambiguity, Spec §FR-003 vs §US1 scenario 4]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
- CHK002, CHK007, CHK008, CHK009, CHK013, CHK014, CHK015 were resolved via spec.md edits (FR-001,
  FR-002, FR-003, FR-010, FR-013, FR-014 rewrites) — see spec.md's Functional Requirements.
- Remaining unchecked items (CHK001, CHK003-006, CHK010-012) are lower-priority coverage/gap
  items (self-approval, Project-archived-mid-invitation, capability-matrix completeness beyond
  the acceptance scenarios) — deferred to human review rather than blocking `/speckit-tasks`,
  consistent with how 003's checklist was handled.
