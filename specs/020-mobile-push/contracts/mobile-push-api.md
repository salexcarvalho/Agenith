# API Contract: Mobile Push

All endpoints require an authenticated session and operate only on the requester's own data
(mirrors 017's `notifications-api.md` scoping — device registrations and push preferences are
always user-scoped).

## POST /api/notifications/devices

Registers or re-registers a device's push token for the authenticated user (FR-001).

Body: `{ "platform": "ios"|"android", "push_token" }`.

**200** `{ "id", "platform", "push_token", "status": "active", "registered_at" }`. Idempotent on
`(user_id, push_token)` — re-registering the same token refreshes `status` to `active` rather than
creating a duplicate row.

## DELETE /api/notifications/devices/{device_registration_id}

Revokes a device registration (FR-002) — called on sign-out.

**200** `{ "id", "status": "revoked", "revoked_at" }`.

**404** Not found, or belongs to a different user.

## GET /api/notifications/preferences (extended from 017)

Query params: `project_id` (optional) — when present, returns the effective preference set scoped
to that Project (FR-011).

**200** `[{ "category", "email_enabled", "push_enabled", "project_id" }]` — security-sensitive
categories never appear in this list (FR-012, mirrors 017's FR-011 rule extended to push).

## PUT /api/notifications/preferences/{category}

Body: `{ "email_enabled"?, "push_enabled"?, "project_id"? }`. Extends 017's existing endpoint
additively — `push_enabled` and `project_id` are new optional fields; omitting them preserves 017's
original email-only, non-Project-scoped behavior exactly.

**200** Updated preference.

**400** `category_not_configurable` — attempted to set a security-sensitive category (unchanged from
017).

## Internal (not directly user-facing — called by the push-send path)

`send_push_notification(notification_id, recipient_user_id)` — Python function call, not an HTTP
endpoint, invoked from the same call site as 017's `send_email_notification` (both triggered by
`create_notification`'s single entry point). Resolves the recipient's active `DeviceRegistration`
rows, sends via `PushNotificationPort` to each, writes one `NotificationDelivery` row per device
(data-model.md fan-out note), and marks any device with an invalid-token failure as `status:
invalid` (FR-008).

## Mobile-consumed deep link payload shape

A push notification payload delivered to the device includes a `deep_link` field
(`{ "entity_type", "entity_id", "project_id" }`) that the mobile app (018/019's existing
navigation) resolves to a specific screen on tap (FR-010) — this is a payload shape convention, not
a new backend endpoint; the mobile app's existing screens and their existing access checks govern
what is actually shown (spec.md Edge Cases).
