# Accessibility, i18n Completeness & Persistence Consistency Checklist: i18n, Theme & Design System

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — i18n
completeness (Constitution XIII), accessibility measurability (Constitution XIV), and
preference-persistence consistency across US1/US2's cross-device scenarios.
**Created**: 2026-08-13
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[x]` means the
reviewer determined the requirements-quality criterion is satisfied, not that implementation is
complete.

## i18n Completeness (Constitution XIII)

- [ ] CHK001 Does FR-001's "no user-facing string hardcoded" scope apply only to shell/foundation components built by this feature, or could a reader interpret it as retroactively requiring 002's already-shipped `auth/i18n/messages.ts` content to be re-audited beyond the consolidation FR-013 already requires? [Clarity, Ambiguity, Spec §FR-001, §FR-013]
- [x] CHK002 Is the fallback behavior (FR-005) specified precisely enough to distinguish "missing key in pt-BR falls back to en-US value" from "missing key in en-US (the default itself)" — what happens if the default locale is also missing the key? [Completeness, Gap, Spec §FR-005]
- [ ] CHK003 Does the spec define whether locale-formatted values (dates, numbers) are in scope, or is FR-001's "user-facing string" scope explicitly limited to static UI copy, leaving date/number formatting unaddressed? [Gap, Coverage]

## Accessibility Measurability (Constitution XIV)

- [x] CHK004 Is "visible focus indicator meeting baseline accessibility contrast" (FR-012) measurable without the Assumptions section's WCAG 2.1 AA reference, or does FR-012 need to inline that reference itself rather than relying on a separate Assumptions bullet a reader might miss? [Measurability, Spec §FR-012, §Assumptions]
- [ ] CHK005 Does SC-005's "representative contrast check" define what counts as representative — every token pairing, or only the ones used in shell surfaces plus the one reference primitive named in US4? [Measurability, Spec §SC-005]
- [x] CHK006 Are keyboard-navigation requirements (FR-012) specific about tab order (logical reading order matching visual order) or only about reachability/focus-visibility, leaving tab-order correctness unaddressed? [Gap, Coverage]

## Preference Persistence Consistency

- [ ] CHK007 Does FR-003/FR-008's "persist across sessions and devices" specify behavior when the same user has different preferences saved from two different devices before either syncs (last-write-wins vs. conflict handling), or is this left unaddressed as an unlikely edge case? [Gap, Edge Case]
- [ ] CHK008 Is the precedence rule in Edge Cases ("saved preference takes precedence over browser/OS defaults... only used before any saved preference is known") unambiguous about what happens during the brief window before an authenticated request confirms whether a saved preference exists — does the UI flash a default before correcting, or is this explicitly out of scope for this feature's requirements? [Gap, Ambiguity, Spec §Edge Cases]
- [x] CHK009 Does the spec distinguish an unauthenticated visitor's theme/locale handling (no User to persist against) from an authenticated user's, or does FR-003/FR-006/FR-008 implicitly assume every visitor is authenticated? [Coverage, Gap, Spec §FR-003, §FR-006, §FR-008]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
- CHK002, CHK004, CHK006, CHK009 resolved via spec.md edits (FR-003, FR-005, FR-006, FR-008,
  FR-012 rewrites — unauthenticated visitor handling, default-locale-missing-key resolution, WCAG
  reference inlined into FR-012, tab-order requirement added).
- Remaining unchecked items (CHK001, CHK003, CHK005, CHK007, CHK008) are lower-priority
  gap/measurability refinements — deferred to human review, consistent with 003/004's handling.
