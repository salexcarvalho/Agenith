# Phase 1 Data Model: User Account Lifecycle

## Entity changes

### `User` (extends `identity/domain/entities.py`)

| Field | Type | Notes |
|---|---|---|
| `lifecycle_state` | `LifecycleState` enum (`active`\|`inactive`\|`deleted`) | New. Default `active`. Drives login eligibility. |
| `deactivated_by_user_id` | `UUID \| None` | New. Self-reference to `users.id`. `None` when `lifecycle_state == active`. Equal to the account's own id when self-deactivated; equal to the administrator's id when administratively deactivated. Determines reactivation eligibility (FR-007/FR-008). Cleared on reactivation. |
| `lifecycle_changed_at` | `datetime \| None` | New. Timestamp of the most recent lifecycle transition, for display in Organization member lists (SC-005). |

Validation rules:
- `lifecycle_state` transitions allowed: `active → inactive`, `inactive → active`, `active → deleted`, `inactive → deleted`. `deleted` is terminal (FR-009: no transition out of `deleted`).
- `deactivated_by_user_id` MUST be set whenever `lifecycle_state == inactive`, and MUST be `None` whenever `lifecycle_state` is `active` or `deleted` (deletion clears it — deletion audit already captured the actor per FR-012, so the live row no longer needs it).

### `UserProfile` (existing, `identity/domain/entities.py`) — no schema change

On deletion, `display_name`, `avatar_object_key`, `avatar_content_type` are set to `None` by
the deletion application service (Decision 4). No new column required.

### `OrganizationMembership` (existing, `memberships/domain/entities.py`) — no schema change

Ownership transfer mutates two existing rows' `role` field within one transaction; no new
column required.

### New: Lifecycle audit event types (no new table — extends existing enums)

`identity/infrastructure/audit.py` `AuditEventType` literal gains:
- `account_deactivated` — metadata: `{"actor": "self"|"admin", "organization_id": str | null}`
- `account_reactivated` — metadata: `{"actor": "self"|"admin"}`
- `account_deletion_requested` — recorded before anonymization (FR-012)
- `account_deleted` — recorded after anonymization completes, confirms success

`memberships/domain/entities.py` `AuthorizationAuditEventType` gains:
- `OWNERSHIP_TRANSFERRED` = `"ownership_transferred"` — metadata: `{"organization_id": str, "from_user_id": str, "to_user_id": str}`

## State transitions

```text
                 self-deactivate                  self-reactivate
        ┌──────────────────────────►  inactive  ◄──────────────────────────┐
        │   (deactivated_by = self)     │   ▲    (only if deactivated_by   │
   ACTIVE                                │   │     == self)                │
        │   admin-deactivate             │   │   admin-reactivate           │
        └──────────────────────────►     │   └─── (only if deactivated_by │
                                          │         != self, actor is       │
                                          │         Org ADMIN/OWNER)        │
                                          │
                          self-delete (from active or inactive)
                                          │
                                          ▼
                                       DELETED  (terminal — no transitions out)
```

Guard on every arrow into `inactive` or `DELETED` from a state where the user holds an
Organization `OWNER` role: the last-active-OWNER check (Decision 2) must pass for every
Organization where the user is currently the sole active OWNER, or the transition is
rejected before any row is written.

## New application-service contracts (internal, not HTTP)

- `deactivate_account(actor_id, target_user_id) -> None` — `actor_id == target_user_id` for
  self-service; otherwise `actor_id` must hold `ASSIGN_ORG_ROLE`-equivalent capability
  (reuse `Capability.ASSIGN_ORG_ROLE`, the same capability that already governs Organization
  role changes) in at least one Organization the target belongs to.
- `reactivate_account(actor_id, target_user_id) -> None` — eligibility per FR-007/FR-008.
- `delete_account(actor_id, target_user_id) -> None` — `actor_id` MUST equal `target_user_id` (Clarification Q1: self-service only).
- `transfer_ownership(actor_id, organization_id, to_user_id) -> None` — `actor_id` must
  currently hold `OWNER` role in `organization_id`; `to_user_id` must already be a member of
  `organization_id`.

All four raise a shared `LastActiveOwnerError(organization_ids: list[UUID])` when the guard
fails, which the API layer maps to `409 Conflict` with the blocking Organization ids in the
response body (spec Scenario: "the block message enumerates every Organization still
missing another active OWNER").
