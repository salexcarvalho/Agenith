# Credential Exposure, Revocation Timing & Tenant Isolation Checklist: Files & Storage

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — storage
credential non-exposure (Constitution XI), presigned-URL revocation timing precision, and
tenant-isolated storage-key policy (Constitution IV, XIX).
**Created**: 2026-08-13
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[x]` means the
reviewer determined the requirements-quality criterion is satisfied, not that implementation is
complete.

## Credential Exposure

- [x] CHK001 Is FR-011's "never returned to any client" scoped precisely enough to cover error responses/logs/stack traces, not only successful response bodies? [Coverage, Spec §FR-011]
- [x] CHK002 Does the spec distinguish a presigned URL itself (which necessarily embeds a signature derived from the secret key, by design of the S3 signing scheme) from the raw credential values — is it clear that URL issuance is not itself a credential leak, while returning the raw access/secret key would be? [Clarity, Ambiguity, Spec §FR-011]

## Revocation Timing Precision

- [x] CHK003 Is US2 scenario 3's "a previously issued URL is not proactively invalidated" precise enough to set correct expectations — does the spec make clear this is an accepted, bounded risk window (limited by the short TTL) rather than an oversight, so a reviewer doesn't mistake it for a missed requirement? [Clarity, Spec §US2 scenario 3, §FR-006]
- [x] CHK004 Does the spec quantify "short-lived" (FR-006, SC-002) with an actual bound, or leave the TTL fully unspecified at the requirements level, deferring entirely to plan.md/research.md? [Measurability, Spec §FR-006, §SC-002]

## Tenant-Isolated Storage-Key Policy

- [x] CHK005 Does FR-002's "tenant-prefixed storage location" specify enough about the isolation guarantee to be testable — e.g., that no valid storage key for one Project's file could be guessed/constructed to overlap another Project's namespace? [Measurability, Spec §FR-002]
- [x] CHK006 Does the spec address whether storage-key prefixes need to survive a Project or Organization being renamed (003 allows renames) — is this explicitly out of scope because keys use identifiers rather than names, or does a reader need to infer that? [Gap, Ambiguity, Spec §FR-002]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
- All 6 items resolved via spec.md edits (FR-002, FR-006/US2 scenario 3, FR-011 rewrites —
  identifier-based key isolation made explicit, revocation-window trade-off framed as accepted
  not overlooked, credential-vs-presigned-URL distinction clarified, error/log surface added to
  FR-011's scope).
