# API Contract: Notification Center & Email

All endpoints require an authenticated session and operate only on the requester's own data
(FR-017). No Project/Organization-scoping needed — notifications are always user-scoped.

Paths below reflect the actual `main.py` router-registration convention (no `/api/` prefix — the
originally-drafted paths used one; same correction made by every contract from 009 onward).

## GET /notifications

Query params: `unread_only` (optional).

**200** `[{ "id", "event_type", "content_snapshot", "read", "created_at" }]` ordered by recency.

## POST /notifications/{notification_id}/read

**200** `{ "id", "read": true, "read_at" }`.

**404** Not found, or belongs to a different user.

## GET /notifications/preferences

**200** `[{ "category", "email_enabled" }]` — security-sensitive categories never appear in this
list (they cannot be configured, FR-011).

## PUT /notifications/preferences/{category}

Body: `{ "email_enabled" }`.

**200** Updated preference.

**400** `category_not_configurable` — attempted to set a security-sensitive category.

## Internal (not directly user-facing — called by 002 (password reset/email verification), 004 (invitation lifecycle), 013 (approval requests))

`create_notification(db, settings, recipient_user_id, event_type, content_snapshot, language=None, dedup_key=None, template_context=None)` — the single entry point
(research.md Decision 2), Python function call, not an HTTP endpoint, since callers are other
backend modules within the same monolith, not external clients.
