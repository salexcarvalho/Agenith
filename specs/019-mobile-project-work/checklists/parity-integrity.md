# Web-Parity, No-Duplication & AI-Acceptance Checklist: Mobile Project Work

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — no
client-side business-rule duplication (Constitution VII), RBAC/approval behavioral parity with Web,
and the AI-suggestion explicit-acceptance guarantee.
**Created**: 2026-08-14
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## No Business-Rule Duplication

- [x] CHK001 Does FR-008 explicitly prohibit a client-side reimplementation of WIP-limit logic, rather than leaving it ambiguous whether mobile might pre-validate locally? [Clarity, Spec §FR-008, plan.md Constraints]
- [x] CHK002 Does FR-011 explicitly prohibit a separate mobile-side self-approval check, requiring the server's existing check to be the sole enforcement point? [Clarity, Spec §FR-011]

## RBAC/Approval Parity

- [x] CHK003 Does SC-001 provide a concrete, testable definition of "same RBAC checks" (same endpoint, same server response), not a subjective parity claim? [Measurability, Spec §SC-001]
- [x] CHK004 Does the spec address what happens when a mobile-displayed list (e.g., Ideas, cached briefly during a screen session) becomes stale relative to a server-side permission change mid-session — is this acknowledged as an accepted eventual-consistency behavior (mirroring 019's own Edge Cases entry for approval-decided-elsewhere), or left unaddressed for this specific case? [Gap, Edge Case]

## AI-Acceptance Guarantee

- [x] CHK005 Does FR-013 make the "explicit acceptance" requirement structurally consistent with 015/016's precedent (same pattern, not a divergent mobile-specific variant)? [Consistency, Spec §FR-013, research.md Decision 2]
- [x] CHK006 Does the shared `ai-assist` component design (research.md Decision 2) reduce the risk of the two call sites (Idea editor, Task editor) diverging in acceptance-enforcement behavior, and is this reflected as a testable requirement rather than only an implementation note? [Measurability, plan.md Testing Strategy item 4]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
