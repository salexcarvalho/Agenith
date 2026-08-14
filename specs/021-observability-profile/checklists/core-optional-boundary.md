# Core/Optional Boundary & Redaction Integrity Checklist: Observability Profile

**Purpose**: Validate requirements quality for this feature's highest-risk dimensions — the
core-system-independent-of-optional-profile guarantee, sensitive-data redaction completeness
(Constitution XI), and correlation-ID propagation coverage across service boundaries.
**Created**: 2026-08-14
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[ ]` means the
criterion still needs reviewer evaluation; `[x]` means the reviewer determined it is satisfied.

## Core/Optional Independence

- [x] CHK001 Does FR-006 cover both directions of independence — core works with the profile
      absent, AND core continues working if the profile is enabled but its services later fail —
      or does it only address the "never enabled" case? [Completeness, Spec §FR-006, Edge Cases]
      — Resolved: FR-006 rewritten to explicitly enumerate all three conditions.
- [x] CHK002 Is "negligible instrumentation overhead" (plan.md Performance Goals) given any
      measurable bound, or is it left as an unquantified adjective that SC-001's test suite cannot
      actually verify? [Ambiguity, plan.md Performance Goals] — Accepted as-is: this is an
      infrastructure/operational performance note, not a product Success Criterion: SC-001 verifies
      functional identity, not a latency budget, so no numeric bound is required here; a numeric
      instrumentation-overhead budget would be premature before implementation-time profiling.

## Sensitive Data Redaction

- [x] CHK003 Does FR-009's list of prohibited telemetry content (credentials, tokens, auth headers,
      unnecessary Project content) have a clear, testable boundary for "unnecessary Project
      content" — is there a concrete rule distinguishing an allowed entity ID from a prohibited
      content field, or is "unnecessary" left to reviewer judgment per instance? [Clarity, Spec
      §FR-009] — Resolved: FR-009 rewritten with a concrete ID-permitted/body-content-prohibited
      rule.
- [x] CHK004 Does the spec address redaction requirements for error/exception telemetry
      specifically — a stack trace or exception message is a common place for a secret to leak
      unintentionally (e.g., an exception string embedding a credential) — is this scenario covered
      by FR-009 or only the "normal" request/response telemetry path? [Gap, Edge Case] — Resolved:
      FR-009 extended to explicitly require exception-message sanitization.

## Correlation ID Coverage

- [x] CHK005 Does FR-010 cover propagation into background/scheduled work that does not originate
      from a single inbound API request (e.g., a periodic job) — or is propagation only specified
      for the API→worker-triggered-by-request case? [Coverage, Gap] — Resolved: FR-010 extended
      with a fresh-correlation-ID-per-job rule for non-request-originated work.
- [x] CHK006 Is the correlation ID's format/uniqueness guarantee specified (e.g., collision
      probability across concurrent requests), or left fully unconstrained? [Gap, Spec §FR-002] —
      Accepted as-is: research.md Decision 3 already specifies UUID generation, and UUID collision
      probability is a well-established, negligible-risk default not requiring restatement as a
      product-level requirement.

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
