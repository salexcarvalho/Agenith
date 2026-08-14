# Data Model: Mobile Push

## DeviceRegistration (new)

Represents a single mobile device's push-token registration for one user.

| Field | Type | Notes |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | FK → User. Owning user (FR-001). |
| platform | enum(`ios`, `android`) | Device platform, informational — delivery path is FCM for both (Clarifications). |
| push_token | string | Opaque token from the OS/Firebase SDK. Never logged in plaintext (Constitution XI). |
| status | enum(`active`, `revoked`, `invalid`) | `active` on registration; `revoked` on explicit sign-out (FR-002); `invalid` on a detected send-failure due to a bad token (FR-008). |
| registered_at | timestamp | |
| revoked_at | timestamp, nullable | Set when status transitions to `revoked` or `invalid`. |

**Constraints**:
- A user MAY have multiple `DeviceRegistration` rows, each independent (FR-003, User Story 1
  scenario 4) — no uniqueness constraint across a user's devices beyond `(user_id, push_token)`
  uniqueness to prevent duplicate rows for the same token.
- Push delivery only ever targets rows with `status = active`. `revoked`/`invalid` rows are
  retained (not deleted) for audit purposes (Constitution XII), consistent with 016's
  never-write-a-dead-end-status precedent applied in reverse: here the row itself IS the audit
  trail of a device's registration lifecycle, so it stays.

## NotificationDelivery (extends 017)

017's `channel` column (previously `email`-only, per 017's own data-model.md note anticipating
this) gains a new enum value:

| Field | Type | Notes |
|---|---|---|
| channel | enum(`email`, `push`) | Extended with `push` (FR-006). |
| device_registration_id | UUID, nullable | FK → DeviceRegistration. Populated only when `channel = push` — identifies which device a specific push attempt targeted (supports FR-009's per-attempt inspectability and FR-008's per-registration invalidation). |

All other `NotificationDelivery` fields (outcome, attempted_at, notification_id) are unchanged from
017 and apply identically to the `push` channel — a push send is one more independently-tracked
delivery attempt, exactly like an email send (FR-007).

**Note on fan-out**: When a `Notification` is pushed to a user with multiple valid
`DeviceRegistration` rows, one `NotificationDelivery` row is created per targeted device (not one
shared row) — this is what makes per-device failure (FR-008) independently trackable and
distinguishable from a different device's success for the same underlying `Notification`.

## NotificationPreference (extends 017)

| Field | Type | Notes |
|---|---|---|
| project_id | UUID, nullable | NEW. When set, this preference row applies only to events for that specific Project (FR-011, Edge Cases); when null, it applies at the user's existing per-category default scope (017's original behavior, unchanged). |
| applies_to_push | boolean | NEW. Whether this preference row governs the `push` channel (additive to 017's existing email applicability) — a user may independently disable push for a category while keeping email enabled, and vice versa. |

**Resolution order for a given event/user/category** (FR-011): a Project-scoped row (matching the
event's Project) takes precedence over a user's category-level default row; if neither exists, the
safe default (enabled) applies — identical precedence-and-default logic to 017's FR-012, extended
with one additional lookup step for the Project-scoped case.

**Note on security-sensitive categories**: as in 017, categories marked security-sensitive have no
preference row path at all for the `push` channel either (FR-012) — the un-disableable rule applies
identically across email and push.

## Relationships

```text
User 1──* DeviceRegistration
Notification 1──* NotificationDelivery (channel=email|push)
DeviceRegistration 1──* NotificationDelivery (channel=push only, nullable FK)
User 1──* NotificationPreference (optionally scoped by project_id)
Project 1──* NotificationPreference (via optional project_id)
```

No new backend entities are introduced beyond `DeviceRegistration` — push delivery reuses 017's
`Notification`/`NotificationDelivery` model exactly, consistent with this feature's "extend, don't
duplicate" framing (research.md Decision 2).
