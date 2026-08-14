# Push Delivery Integrity Checklist: Mobile Push

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — vendor
adapter isolation (Constitution VII), cross-channel failure independence, device-token lifecycle
correctness, and tenant isolation for push delivery.
**Created**: 2026-08-14
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Vendor Adapter Isolation

- [x] CHK001 Does FR-004 make "no vendor-specific logic outside the adapter" objectively verifiable
      (e.g., via a code-structure test), rather than a subjective design intent? [Measurability,
      Spec §FR-004, SC-001]
- [x] CHK002 Does the spec address what happens if the Apprise-based adapter is later replaced —
      is there a requirement that the replacement must satisfy the same `PushNotificationPort`
      contract, or is this left implicit? [Gap, Edge Case] — Resolved: FR-004a added, Edge Cases
      updated.

## Cross-Channel Failure Independence

- [x] CHK003 Does FR-007 explicitly cover the case of a partial multi-device failure (one of a
      user's two devices fails, the other succeeds) — is the in-app/email outcome still guaranteed
      unaffected regardless of how many push attempts fail? [Clarity, Spec §FR-007, data-model.md
      fan-out note] — Resolved: FR-007 rewritten to cover partial multi-device failure explicitly.
- [x] CHK004 Is it specified whether a push send is attempted synchronously in the same request/
      transaction as in-app notification creation, or asynchronously — and if unspecified, is that
      an intentional deferral to planning rather than a requirements gap? [Gap, plan.md Constraints]
      — Resolved: plan.md Constraints now states synchronous, matching 011/016/017 precedent.

## Device Token Lifecycle

- [x] CHK005 Does FR-008 clearly distinguish an "invalid/expired token" failure (which invalidates
      the registration) from a transient/generic adapter failure (which should not invalidate the
      registration) — or could the requirement be misread as invalidating on any failure type?
      [Ambiguity, Spec §FR-008] — Already clear as written; no change needed.
- [x] CHK006 Are the state transitions for `DeviceRegistration.status` (active → revoked,
      active → invalid) exhaustively defined, with no transition left ambiguous (e.g., can a
      `revoked` device re-register and return to `active`)? [Completeness, data-model.md] —
      Resolved: new Edge Case added clarifying re-registration always creates/refreshes a row for
      the new token; a revoked/invalid row never transitions back in place.

## Tenant/Access Isolation

- [x] CHK007 Does FR-013 cover the specific case of a user losing Project access between when a
      notification-worthy event occurs and when the push send is actually attempted (a timing gap),
      not just the steady-state case? [Edge Case, Gap] — Resolved: new Edge Case added, send-time
      access check governs, mirrors 014's precedent.
- [x] CHK008 Is the Project-scoped preference override (FR-011) requirement clear about precedence
      when a user has both a Project-scoped and a category-level default preference that conflict,
      with a single deterministic resolution order? [Clarity, Spec §FR-011, data-model.md resolution
      order] — Resolved: FR-011 now states the precedence rule explicitly.

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
