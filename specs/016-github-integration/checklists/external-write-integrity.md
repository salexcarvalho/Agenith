# Failure-Atomicity, Duplicate-Prevention & Credential-Exposure Checklist: GitHub Integration

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — no
Agenith-state corruption on GitHub outage (Constitution XI), duplicate-issue prevention, and
credential non-exposure (mirroring 010's precedent for a new vendor).
**Created**: 2026-08-14
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Failure Atomicity

- [x] CHK001 Does FR-011 specify precisely what "no corruption" means (no partial/orphaned link record), rather than a vague "handle gracefully" statement? [Measurability, Spec §FR-011]
- [x] CHK002 Does the spec address the asymmetric case where GitHub's API call actually succeeds but Agenith's own follow-up write fails (an issue now exists on GitHub with no Agenith record of it) — is this acknowledged as a residual risk with a defined mitigation (duplicate-prevention on retry), or left unaddressed? [Gap, plan.md Constraints, research.md Decision 3]

## Duplicate Prevention

- [x] CHK003 Does FR-012 specify the exact condition that counts as "already has an active link" precisely enough to be testable (presence of any `TaskGithubRef` row with `external_id` populated)? [Measurability, Spec §FR-012, data-model.md]
- [x] CHK004 Does the spec address whether a Task whose only existing `TaskGithubRef` is in `failed` status (from a prior failed attempt, FR-011) should be treated as "already linked" (blocking retry) or as eligible for a fresh attempt — FR-012's "active link" wording doesn't clearly resolve this given research.md Decision 3 says no row is written on failure at all. [Ambiguity, Spec §FR-012, data-model.md]

## Credential Exposure

- [x] CHK005 Does FR-002 explicitly reuse 010's already-audited non-exposure guarantee rather than restating a weaker or differently-scoped version of it? [Consistency, Spec §FR-002, research.md Decision 2]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
