# API Contract: Notification Center & Email

All endpoints require an authenticated session and operate only on the requester's own data
(FR-017). No Project/Organization-scoping needed — notifications are always user-scoped.

## GET /api/notifications

Query params: `unread_only` (optional).

**200** `[{ "id", "event_type", "content_snapshot", "read", "created_at" }]` ordered by recency.

## POST /api/notifications/{notification_id}/read

**200** `{ "id", "read": true, "read_at" }`.

**404** Not found, or belongs to a different user.

## GET /api/notifications/preferences

**200** `[{ "category", "email_enabled" }]` — security-sensitive categories never appear in this
list (they cannot be configured, FR-011).

## PUT /api/notifications/preferences/{category}

Body: `{ "email_enabled" }`.

**200** Updated preference.

**400** `category_not_configurable` — attempted to set a security-sensitive category.

## Internal (not directly user-facing — called by 003/004/013)

`create_notification(recipient_user_id, event_type, content_snapshot)` — the single entry point
(research.md Decision 2), Python function call, not an HTTP endpoint, since callers are other
backend modules within the same monolith, not external clients.
