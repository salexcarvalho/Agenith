# Release Safety & Backup Integrity Checklist: Hardening, Backup & Release

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — backup/
restore correctness guarantees (not just completion), release-gate integrity against waiver misuse,
and rollback completeness for irreversible database migrations.
**Created**: 2026-08-14
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Backup/Restore Correctness

- [x] CHK001 Does FR-009's "verification step" have a concrete, testable definition of what counts
      as "matches the source" (e.g., row counts, checksums, specific entity spot-checks), or is
      "matches" left to reviewer judgment with no measurable comparison method? [Measurability,
      Spec §FR-009] — Resolved: FR-009 rewritten with a concrete two-part definition (row counts +
      representative entity spot-check).
- [x] CHK002 Does the spec address what happens when a backup or restore procedure itself fails
      partway through (e.g., disk full mid-dump) — is a partial/corrupt artifact ever left in a
      state that could be mistaken for a valid backup? [Gap, Edge Case] — Resolved: new FR-009a
      added.

## Release Gate Integrity

- [x] CHK003 Does FR-013's waiver mechanism have any requirement preventing indefinite/unreviewed
      waivers from silently accumulating (e.g., an expiry or periodic re-review expectation), or
      could a waiver be applied once and never revisited? [Gap, Spec §FR-013] — Resolved: FR-013
      extended with an expiry/periodic-re-review requirement.
- [x] CHK004 Is "known-critical finding" (FR-012, SC-004) precise enough to be objectively
      evaluated by the scanning tool's own output, or could "critical" be interpreted
      inconsistently across the three scan types (dependency/secret/container), each of which may
      have a different native severity scale? [Clarity, Spec §FR-012] — Resolved: new FR-013a
      added, clarifying each scan type applies its own native Critical-equivalent threshold.

## Rollback & Migration Reversibility

- [x] CHK005 Does FR-015 require the reversibility classification (Edge Cases: reversible vs.
      irreversible) to be recorded and checked BEFORE a migration is included in a release, or only
      documented after the fact — i.e., can an irreversible migration reach production without the
      required backup-immediately-before-promotion step ever having been enforced? [Clarity, Spec
      §FR-014, FR-015] — Resolved: FR-015 extended to require pre-promotion enforcement via the
      release checklist gate, not after-the-fact documentation.
- [x] CHK006 Does the spec address rollback when the failure is discovered after user data has
      already been written under the new release's schema/behavior (not just "the deploy itself
      failed") — is data-loss risk on rollback-after-writes acknowledged, or does FR-015 implicitly
      assume rollback always happens before any new data exists? [Gap, Edge Case] — Resolved: new
      FR-015a added, explicitly acknowledging this as an operator-judgment risk.

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
