# Phase 0 Research: User Account Lifecycle

No `NEEDS CLARIFICATION` markers remained in the Technical Context — this feature reuses
established patterns from the codebase rather than introducing new technology. Research
below documents the concrete decisions made against those existing patterns.

## Decision 1: Lifecycle state storage

**Decision**: Add `lifecycle_state` (enum: `active`/`inactive`/`deleted`, default `active`),
`deactivated_by_user_id` (nullable FK to `users.id`, self-reference), and
`lifecycle_changed_at` (nullable timestamp) columns directly on `UserModel`, rather than a
separate `user_lifecycle_events` table as the source of current state.

**Rationale**: `UserModel` already carries account-critical fields (`email_verified_at`,
`password_hash`) checked on every login path (`identity/api/router.py` login flow reads
`UserModel` once). Keeping current state on the row avoids a join on the hot login path.
`deactivated_by_user_id` is the field that decides self-service vs. administrative
reactivation eligibility (FR-008); it must be queried alongside the state, so it belongs on
the same row. History of *past* transitions lives in the audit trail (Decision 3), not in a
second source of truth.

**Alternatives considered**: A dedicated `user_lifecycle` table (1:1 with `users`) — rejected
as an unnecessary join for every login when the existing `UserProfileModel` precedent
(feature 023) already shows 1:1 side-tables are used for *non-critical* projections
(display name/avatar), not authentication-critical checks.

## Decision 2: Atomic last-active-OWNER guard

**Decision**: Enforce the invariant inside the same DB transaction as the state change using
`SELECT COUNT(*) FROM organization_memberships WHERE organization_id = :id AND role = 'OWNER' AND user_id IN (SELECT id FROM users WHERE lifecycle_state = 'active') FOR UPDATE OF organization_memberships`
(row-locking the candidate OWNER membership rows of the affected Organization(s)) before
committing a deactivation/deletion/ownership-transfer-demotion. If the resulting active-OWNER
count would drop to zero, raise a domain error and roll back.

**Rationale**: Spec Edge Cases explicitly requires the invariant to survive concurrent
requests, not just single-request validation (SC-003: "0% ... including under
concurrent/racing requests"). A count-then-act check without locking is a classic
TOCTOU race. `FOR UPDATE` on the relevant membership rows is the standard Postgres pattern
already implicitly relied on elsewhere in the codebase for invariant-guarded writes (e.g.
approval decision recording in feature 013 uses row locks for the same class of race).

**Alternatives considered**: A partial unique index or CHECK constraint enforcing "at least
one OWNER per organization" — rejected because Postgres constraints cannot express an
aggregate ("at least one row matching X") across a table; a trigger could, but triggers are
harder to test/reason about within this codebase's existing SQLAlchemy-only migration
pattern and would be the first trigger in the project (avoid introducing a new pattern for
one feature). Application-level advisory lock (`pg_advisory_xact_lock` keyed by organization
id) — viable alternative, rejected only because row-locking the actual membership rows is
more precise (no risk of forgetting to acquire the advisory lock in a future code path that
touches the same rows).

## Decision 3: Audit trail extension point

**Decision**: Add four new `AuditEventType` literals to `identity/infrastructure/audit.py`
(`account_deactivated`, `account_reactivated`, `account_deletion_requested`,
`account_deleted`) for identity-scoped events, and one new
`AuthorizationAuditEventType` (`OWNERSHIP_TRANSFERRED`) to
`memberships/domain/entities.py` for the Organization-scoped ownership transfer, following
each module's existing convention exactly (identity events are `Literal[...]` strings
written via `AuditWriter`; membership events are a domain `Enum` written via the existing
`AuthorizationAuditEventRepository`).

**Rationale**: Two audit mechanisms already coexist in the codebase (`identity`'s
`AuthAuditEventModel` for auth-lifecycle events like `login_success`/`password_changed`, and
`memberships`'s `AuthorizationAuditEventType` for role/capability events). Account lifecycle
state (deactivate/reactivate/delete) is an identity concern; ownership transfer is a role
change and is a memberships concern. Splitting along this existing boundary avoids inventing
a third audit mechanism (Constitution VI: no new module boundary without justification) and
keeps each event queryable through the surface that already lists its category
(`GET /authorization-audit-events` for role changes, per-user auth audit for account state).

**Alternatives considered**: A single unified `lifecycle_audit_events` table spanning both
concerns — rejected; it would duplicate the two existing, already-tested audit write paths
for no discoverability benefit, and FR-006 only requires every action to be *auditable*, not
that all four action types share one physical table.

## Decision 4: Deletion anonymization mechanics

**Decision**: On deletion, overwrite `UserModel.email` with a stable irreversible token
(`deleted-{user_id}@deleted.invalid`), overwrite `password_hash` with a random unusable value
(never null — some code paths may assume non-null), null out `UserProfileModel.display_name`
and `avatar_object_key`/`avatar_content_type`, revoke all sessions, and set
`lifecycle_state = 'deleted'`. Foreign-key-referencing rows (tasks, comments, approval
decisions, audit entries) are left untouched — they still point at the same `user_id`, and
every UI surface that renders an author name already resolves through a user lookup, which
now returns the anonymized `UserProfileModel`/`UserModel` row rather than the original data.

**Rationale**: FR-011 requires referential integrity to be preserved and a stable anonymized
label to be shown — resolving the anonymized profile through the *existing* lookup path
(rather than writing a denormalized "Deleted user" string into every historical record) means
every past and future surface that already renders `display_name` automatically shows the
anonymized state with zero additional per-feature code changes, and matches how
`UserProfileModel` (feature 023) was designed as the display-facing projection of `User` in
the first place.

**Alternatives considered**: Hard-delete the `UserModel` row and use `ON DELETE SET NULL` /
a sentinel "unknown user" — rejected: FR-012 requires the deletion audit entry to remain
provable with a stable actor reference after anonymization, which needs the row (and its id)
to keep existing; a null/sentinel FK would also require touching every historical
table's rendering logic instead of the single shared profile-lookup path.

## Decision 5: Deletion confirmation UX

**Decision**: Require the user to type the literal string "DELETE" (locale-invariant,
matching the existing pattern of destructive-action confirmation used industry-wide and
consistent with this project's "Human control" principle in `CLAUDE.md` — never automate a
destructive action merely because it was requested once) before the delete button becomes
enabled, distinct from the single-click confirm dialog used for deactivation.

**Rationale**: Spec Assumptions mandates a typed confirmation distinct from deactivation's
confirmation, and CLAUDE.md's "Human control" section requires deliberate confirmation for
destructive actions. A literal, non-localized token avoids ambiguity/typo tolerance issues
that a translated confirmation word would introduce (e.g. pt-BR "EXCLUIR" vs "DELETAR"
inconsistency risk), while the surrounding dialog copy remains fully localized.

**Alternatives considered**: Type the account's own email — rejected as weaker UX (the email
may already be pre-filled/autocompleted by the browser, defeating the deliberate-friction
purpose) and inconsistent with the fixed keyword pattern used by comparable products.
