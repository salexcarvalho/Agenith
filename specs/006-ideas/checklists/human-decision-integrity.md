# Human Decision Integrity & Lifecycle Coverage Checklist: Ideas

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions —
no-autonomous-transition guarantee (Constitution II/III), lifecycle state-machine coverage, and
scope boundary against the later approval-engine (013) and AI-validation (010+) features.
**Created**: 2026-08-13
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[x]` means the
reviewer determined the requirements-quality criterion is satisfied, not that implementation is
complete.

## No-Autonomous-Transition Guarantee (Constitution II, III)

- [ ] CHK001 Does FR-007's "the system MUST provide no mechanism for a lifecycle transition to occur without an identifiable human actor" preclude a future feature from adding a scheduled/background transition (e.g., auto-archiving stale DRAFT ideas) without a spec amendment, or does the current wording leave room for a well-intentioned "helpful automation" to be added later without recognizing it violates this feature's own guarantee? [Clarity, Spec §FR-007]
- [ ] CHK002 Is the boundary between "AI may suggest a transition" (a future AI-validation feature, per PRD §10's AI-may list) and "a transition still requires human execution" (FR-007) explicit enough that a later feature's spec author would not accidentally conflate an AI *suggestion* endpoint with an AI *action* endpoint? [Clarity, Ambiguity, Spec §FR-007, §FR-014]

## Lifecycle State-Machine Coverage

- [x] CHK003 Does the spec define the complete valid-transition graph unambiguously, or does FR-004's prose description leave room for two different readers to draw different edges (e.g., is REJECTED reachable from APPROVED, or only from IN_REVIEW)? [Completeness, Ambiguity, Spec §FR-004]
- [ ] CHK004 Does the spec address whether PLANNED and IN_EXECUTION states carry different authorization requirements than earlier states (e.g., does entering IN_EXECUTION require a different capability than entering PROPOSED), or is a single uniform "authorized Project member" standard assumed throughout FR-007/FR-008? [Coverage, Gap, Spec §FR-007, §FR-008]
- [ ] CHK005 Is the concurrency requirement (FR-012) specific enough to be tested without ambiguity about what "no longer valid" means for the second concurrent request — does it mean re-validated against the exact same transition rules, or could a second request theoretically succeed via a different valid edge from the new state? [Measurability, Spec §FR-012]

## Scope Boundary Against 013 (Approval Engine) and 010+ (AI Validation)

- [ ] CHK006 Does FR-016's boundary against PRD §14's approval-engine policy machinery specify what happens when 013 ships — will Idea transitions later be required to route through the general approval engine, and if so, is that an anticipated additive change or a potential conflict with this feature's FR-007 (direct human action, no policy layer)? [Gap, Dependency, Spec §FR-016]
- [ ] CHK007 Does the spec's FR-015 extensibility point avoid over-specifying what a later AI-validation feature's data shape will look like, or does it risk constraining 010+'s actual design by being too prescriptive about `IdeaValidationArtifact`'s structure? [Consistency, Spec §FR-015] [Note: data-model.md intentionally kept this minimal — recheck spec.md's own FR-015 wording for the same restraint]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
- CHK003 resolved via spec.md's FR-004 rewrite (explicit transition graph, not prose description).
- CHK001, CHK002, CHK004, CHK005, CHK006, CHK007 remain unchecked — genuine open review items
  (future-automation guardrail wording, PLANNED/IN_EXECUTION capability granularity, concurrency
  precision, 013/010+ boundary durability) deferred to human review rather than blocking
  `/speckit-tasks`, consistent with 003/004/005's handling.
