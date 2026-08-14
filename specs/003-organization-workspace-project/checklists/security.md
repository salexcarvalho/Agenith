# Tenant Isolation, Non-Enumeration & Archival Checklist: Organization, Workspace & Project

**Purpose**: Validate requirements quality for the highest-risk dimensions of this feature —
server-side tenant isolation (Constitution IV), non-enumeration of tenancy entities (FR-016), and
archival edge-case coverage (FR-006).
**Created**: 2026-08-13
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)

**Review Ownership**: Reviewer-owned requirements-quality review artifact. `[x]` means the
reviewer determined the requirements-quality criterion is satisfied, not that implementation is
complete.

## Tenant Isolation (Constitution IV)

- [ ] CHK001 Is "server-side enforcement" for Organization/Workspace/Project access defined precisely enough to distinguish a compliant implementation from one that merely hides unauthorized items in the UI? [Clarity, Spec §FR-011]
- [x] CHK002 Does the spec define the exact membership relationship required at each of the three tenancy levels (Organization, Workspace, Project) separately, or does FR-011's "valid membership/ownership relationship" risk being interpreted as a single flat check across all three? [Clarity, Ambiguity, Spec §FR-011]
- [ ] CHK003 Is the requirement that Workspace/Project creation validates the requester's Organization membership (not just any authenticated session) explicit, or could it be read as "any logged-in user can create a Workspace anywhere"? [Clarity, Spec §FR-003, §FR-007]
- [ ] CHK004 Are requirements defined for what happens when a user's membership is revoked mid-session (Edge Cases), including whether the guarantee is "next request denied" versus "immediate termination" — is the weaker guarantee explicitly chosen, not just implied? [Completeness, Spec Edge Cases]
- [ ] CHK005 Does the spec distinguish tenant-isolation requirements for read paths (GET) from write paths (POST/PATCH/DELETE), or is "authorized" used as a single undifferentiated term across both? [Consistency, Spec §FR-011]

## Non-Enumeration (FR-016)

- [x] CHK006 Is "MUST NOT reveal the existence... via distinguishable status/shape" quantified enough to test — does the spec commit to a specific status code discipline (e.g., always 404, never 403, for unauthorized-but-existing entities), or leave the exact code as an open implementation choice that could still leak existence through some other signal (timing, headers, body shape)? [Measurability, Spec §FR-016]
- [ ] CHK007 Does FR-016 apply uniformly to all three entity levels (Organization, Workspace, Project), or could an implementer reasonably conclude it applies only to Projects since that's where the acceptance scenarios focus? [Coverage, Ambiguity, Spec §FR-016]
- [ ] CHK008 Is the non-enumeration requirement for write operations (creating a Workspace under an Organization the user can't see) as explicit as for read operations, or does the spec's language lean toward read-only enumeration protection? [Completeness, Spec §FR-016]
- [ ] CHK009 Does the spec define whether a PRIVATE Project's existence must be hidden even from other members of its own Workspace (who are not Project members), consistent with the "listing-only" WORKSPACE-visibility clarification, or is this left to be inferred by contrast? [Clarity, Spec Clarifications, §FR-012]

## Archival Edge Cases (FR-006)

- [ ] CHK010 Is "one or more non-archived Projects" the complete and only condition blocking Workspace archival, or are there unstated sub-cases (e.g., a Project that is itself mid-archival, a Project with zero members) that the requirement doesn't address? [Completeness, Spec §FR-006]
- [ ] CHK011 Does the spec define what happens when the last active Project in a Workspace is archived first, then the Workspace is archived immediately after — is there a race condition class here the requirements don't address? [Coverage, Gap, Edge Case]
- [x] CHK012 Is the boundary between "block" and "require explicit confirmation" as two possible FR-006 behaviors fully resolved in the spec, or does "block or require explicit confirmation" leave a genuine implementation ambiguity about which UX the user actually gets? [Ambiguity, Spec §FR-006]
- [x] CHK013 Does the spec define whether archiving the default Workspace (created automatically with the Organization) follows the same rules as a manually created Workspace, or is there an implicit special case left unaddressed? [Gap, Spec §FR-002, §FR-005]
- [x] CHK014 Is there a requirement covering un-archiving (restoring) a Workspace or Project, or is this intentionally out of scope — and if intentional, is that exclusion stated rather than silently absent? [Gap, Assumption]

## Scenario & Acceptance Criteria Quality

- [ ] CHK015 Are all four User Stories' Acceptance Scenarios specific enough to derive a single unambiguous test case each, or do any rely on subjective language that different reviewers could interpret differently? [Clarity, Measurability]
- [ ] CHK016 Does SC-002's "no tenant-boundary check exists only in client-side code" specify how this would be verified (e.g., via a representative negative-path test suite, as stated) with enough precision to know when the criterion is met versus still open? [Measurability, Spec §SC-002]
- [ ] CHK017 Does SC-003's "zero false positives... zero false negatives" define what a "representative test run" must cover to be considered representative, or is the coverage bar itself unspecified? [Measurability, Ambiguity, Spec §SC-003]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied
- Leave items unchecked when they still require clarification, correction, or reviewer evaluation
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers
- `checklists/requirements.md` has a separate built-in lifecycle maintained by `/speckit-specify` and `/speckit-clarify`
- CHK002, CHK006, CHK012, CHK013, CHK014 were resolved via spec.md edits (FR-011, FR-016, FR-006
  rewrites + Assumptions additions) — see spec.md's Clarifications/FR history.
- Remaining unchecked items (CHK001, CHK003-005, CHK007-011, CHK015-017) are lower-priority
  wording/coverage refinements, not open product/security decisions — deferred to human review
  rather than blocking `/speckit-tasks`.
