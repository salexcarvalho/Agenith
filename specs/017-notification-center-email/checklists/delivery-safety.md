# Secret-Leakage, Delivery-Independence & Security-Category-Lock Checklist: Notification Center & Email

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — no secrets
in notification payloads (Constitution XI), in-app notification independence from email delivery
outcome, and the un-disableable nature of security-sensitive email categories.
**Created**: 2026-08-14
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Secret-Leakage Prevention

- [x] CHK001 Does FR-006 specify concretely what counts as a "secret value" (passwords, tokens, credentials) rather than a vague "sensitive data" statement? [Clarity, Spec §FR-006]
- [x] CHK002 Does the spec address the password-reset email's link itself — does it contain a reset token, and if so, is that explicitly reconciled with FR-006's "no secrets" requirement (a reset token embedded in a URL is arguably a secret, yet the email must contain SOME way to reset)? [Gap, Ambiguity, Spec §FR-006, User Story 2 scenario 3]

## Delivery Independence

- [x] CHK003 Does FR-007 make the "unconditional" guarantee testable via a specific write-ordering claim (create notification, then attempt email), not just an aspirational statement? [Measurability, Spec §FR-007, plan.md Constraints]
- [x] CHK004 Does FR-008 clearly separate the two tracked states (read/unread vs. delivery status) so a reader can't conflate "notification read" with "email delivered"? [Clarity, Spec §FR-008, data-model.md]

## Security-Category Lock

- [x] CHK005 Does FR-011 make "cannot be disabled" structurally verifiable (no code path/no configurable row exists for these categories), not just a policy statement? [Measurability, Spec §FR-011, data-model.md]
- [x] CHK006 Is the enumeration of which categories count as "security-sensitive" explicit enough to avoid ambiguity about a category not obviously falling into either bucket? [Completeness, Spec §Assumptions]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
