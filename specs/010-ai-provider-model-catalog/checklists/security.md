# Credential Exposure, Fail-Closed Enforcement & Override-Widening Checklist: AI Provider & Model Catalog

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — credential
non-exposure (Constitution XI), fail-closed catalog default (Constitution VIII/XI), and the
Workspace-override "never widen" invariant (FR-012).
**Created**: 2026-08-13
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Credential Exposure

- [x] CHK001 Does FR-003 explicitly cover error responses/logs, not only successful response bodies (mirroring 008's CHK001 precedent for this same risk class)? [Coverage, Spec §FR-003]
- [x] CHK002 Does the spec distinguish the masked display value (safe to return) from the raw credential (never returned), avoiding ambiguity about what "never exposed" actually excludes? [Clarity, Spec §FR-003, Key Entities]
- [x] CHK003 Does the spec address whether the encryption key/mechanism itself needs rotation support, or is that explicitly deferred as a plan-level/operational concern outside this feature's requirements? [Gap, Assumption]

## Fail-Closed Enforcement

- [x] CHK004 Is FR-007's "default disabled" default stated as a MUST, not an implementation suggestion? [Clarity, Spec §FR-007]
- [x] CHK005 Does FR-010's cascade-disable-on-credential-removal cover both explicit credential deletion AND rotation-that-invalidates (or is rotation exempted because the new credential is presumed valid for the same provider)? [Ambiguity, Spec §FR-010, §FR-004]
- [x] CHK006 Does FR-008 make clear the rejection happens at enable-time, not silently allowing an enabled-but-credential-less state to persist read-only? [Measurability, Spec §FR-008]

## Override Never-Widen Invariant

- [x] CHK007 Does FR-012's "never widen" language get reinforced by a structural design choice (data-model.md's narrow-only delta table) rather than relying solely on a procedural check that could be bypassed by a future code change? [Consistency, Spec §FR-012, data-model.md]
- [x] CHK008 Is there any specified endpoint or requirement that would allow a Workspace override to enable a model beyond the Organization's catalog — and if the contract accidentally introduced one, would this checklist have caught it? [Gap check, Spec §FR-012, contracts/ai-provider-catalog-api.md]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
