# Research: Organization, Workspace & Project

All product-scope decisions (WORKSPACE visibility = listing-only) were already resolved by human
clarification and are recorded in `spec.md`'s Clarifications section. This file covers
implementation-strategy decisions.

## Module boundary: 4 separate modules vs. 1 combined `tenancy` module

- **Decision**: 4 separate backend modules — `organizations`, `workspaces`, `projects`,
  `memberships` — matching `ARCHITECTURE.md`'s Backend module boundaries list exactly.
- **Rationale**: `ARCHITECTURE.md` already names these as 4 distinct boundaries (not a single
  `tenancy` module); building a single combined module would contradict already-approved
  architecture documentation without a concrete reason to deviate. `memberships` specifically
  holds the shared authorization-predicate logic (`is_org_member`, `can_read_project`, etc.) so
  `organizations`, `workspaces`, and `projects` each depend on it rather than duplicating
  membership-check logic three times or creating circular dependencies between the three
  entity-owning modules.
- **Alternatives considered**: Single `tenancy` module — rejected, contradicts `ARCHITECTURE.md`
  without justification. Membership logic embedded inside `organizations`/`projects` directly
  (no shared `memberships` module) — rejected, would force `workspaces` and `projects` to import
  from `organizations`'s internals for cross-cutting membership checks, violating the
  layered-module boundary discipline `001`/`002` established.

## Authorization mechanism

- **Decision**: Every tenant-scoped FastAPI route depends on `identity`'s existing
  `get_current_session` (002) for authentication, then adds a `memberships`-provided FastAPI
  dependency (e.g., `require_organization_member`, `require_project_access`) that raises 403/404
  when the authenticated user lacks the necessary membership row, before any handler logic runs.
- **Rationale**: Constitution IV requires server-side enforcement "regardless of what the client
  requests or displays" (FR-011) — implementing this as a FastAPI dependency (same pattern as
  `002`'s `get_current_session`) means authorization is structurally impossible to bypass by
  forgetting a check inside a handler body; it's enforced at the routing layer itself, consistent
  with `002`'s established dependency-injection authorization pattern.
- **Alternatives considered**: Per-handler manual authorization calls — rejected, the exact
  anti-pattern Constitution IV and `002`'s `002`-established pattern were designed to avoid
  (relies on every future handler author remembering to call the check).

## Non-enumeration for tenancy entities (FR-016)

- **Decision**: Extend `002`'s established non-enumeration discipline (used for account
  registration/password-reset) to Organization/Workspace/Project access: a user without a valid
  membership relationship receives a 404 (not a 403 that would confirm the entity exists but is
  forbidden), for GET/read paths where existence itself is sensitive. Write paths (POST/PATCH/
  DELETE) on an entity the user has no relationship to also return 404, not 403, for the same
  reason.
- **Rationale**: FR-016 explicitly requires this ("MUST NOT reveal the existence... via
  distinguishable status/shape"), directly extending `002`'s SC-006 non-enumeration precedent to
  a new entity type rather than inventing a new disclosure policy.
- **Alternatives considered**: 403 Forbidden for known-but-unauthorized entities — rejected by
  FR-016's explicit non-enumeration requirement; a 403 would confirm the entity's existence to an
  unauthorized prober.

## Workspace archive-with-active-projects behavior (FR-006)

- **Decision**: Block (409 Conflict), not silently allow with confirmation-in-UI-only. The API
  returns an error listing the count of active Projects blocking the archive; the Web UI surfaces
  this as an actionable message ("archive or move N active projects first").
- **Rationale**: A hard block enforced server-side is simpler to reason about and test than a
  confirmation-token flow, and satisfies FR-006's "never a silent cascade" guarantee without
  adding a new confirmation-token mechanism this feature doesn't otherwise need. Constitution
  XVI's testability bar favors the simpler, deterministic behavior.
- **Alternatives considered**: Confirmation-token flow (client must pass a `confirm=true` flag
  after being warned) — rejected as unnecessary complexity for this feature; can be added later
  if product feedback shows the hard block is too rigid, without breaking the contract (adding an
  optional flag is backward-compatible).

## Audit scope for tenancy CRUD

- **Decision**: This feature does not create a new `AuthAuditEvent`-style audit table. FR-017's
  requirement ("record who created each Organization/Workspace/Project, along with
  creation/last-modified timestamps") is satisfied by standard `created_by`/`created_at`/
  `updated_at` columns on each entity, not a separate event-log table.
- **Rationale**: Constitution XII requires sensitive mutations to be "traceable through stable
  identifiers and timestamps" — plain audit columns satisfy this for non-security-sensitive CRUD
  (creating a Workspace is not a security-relevant event the way a login or password reset is).
  `002`'s dedicated `auth_audit_events` table exists specifically for *security-relevant
  authentication* events per its data-model.md; reusing that table for unrelated tenancy CRUD
  would conflate two different audit domains and is not required by this feature's FRs.
- **Alternatives considered**: Writing every Organization/Workspace/Project mutation into `002`'s
  `auth_audit_events` table — rejected, that table's `event_type` enum is scoped to
  authentication events per data-model.md, and conflating tenancy CRUD into it would blur an
  intentionally narrow audit domain without a stated requirement to do so.

## Backend module boundary reuse

- **Decision**: New `organizations`/`workspaces`/`projects`/`memberships` modules under
  `apps/api/src/agenith/`, following the same `api/application/domain/infrastructure` layering
  from `ARCHITECTURE.md`, reusing `agenith.db.session`, `agenith.config.Settings`,
  `agenith.logging`, and `agenith.identity.api.dependencies.get_current_session` from `001`/`002`.
- **Rationale**: These four modules are already named as boundaries in `ARCHITECTURE.md`'s
  Backend module boundaries list — this feature is their first implementation, not a new
  architectural surface.
