# Data Model: Notification Center & Email

## Notification

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| recipient_user_id | UUID (FK → User) | |
| event_type | string | e.g., `invitation_pending_approval`, `approval_request_created`, `comment_mention` |
| content_snapshot | jsonb | Denormalized display content (FR-014) — never a live join to the referenced entity |
| read | boolean | Default `false` |
| read_at | timestamptz, nullable | |
| created_at | timestamptz | |

## NotificationDelivery

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| notification_id | UUID (FK → Notification) | |
| channel | enum(`email`) | Only `email` in this feature's scope; `push` reserved for 020, not added here to avoid speculative schema (consistent with "no premature complexity") |
| status | enum(`sent`,`failed`,`skipped_by_preference`) | Independent of `Notification.read` (FR-008) |
| attempted_at | timestamptz | |
| failure_reason | string, nullable | Non-secret diagnostic info only (FR-009) — never raw SMTP credential/auth error detail that could leak configuration secrets |

## NotificationPreference

| Field | Type | Notes |
|---|---|---|
| user_id | UUID (FK → User, PK) | |
| category | string, PK (composite with user_id) | e.g., `collaboration`, `comment_mention` — security-sensitive categories are NOT represented here at all (FR-011, no row means "always send," and no code path allows disabling these categories in the first place) |
| email_enabled | boolean | Default `true` (FR-012's safe default — absence of a row for a category also means `true`, so the default holds whether or not a row exists) |
| updated_at | timestamptz | |

## Relationships Summary

```text
User (001) 1───* Notification (as recipient)
Notification 1───* NotificationDelivery
User 1───* NotificationPreference
```

## Note on security-sensitive categories

Security-sensitive event types (password reset, email verification) never consult
`NotificationPreference` at all — `send_email_notification.py` sends unconditionally for these
event types, with no preference-check code path reachable for them (FR-011's structural
enforcement, mirroring 012/013's "no code path exists" pattern rather than a runtime flag check that
could be misconfigured).
