# Quickstart: Notification Center & Email

## Prerequisites

- 003/004/013's design artifacts available. A test SMTP capture (e.g., a local debugging SMTP
  server) or a mocked `NotificationPort` for test isolation.

## Validation Scenario 1 — In-app notification and read state (User Story 1)

1. Trigger a 013 `ApprovalRequest` creation naming a user as eligible approver.
2. `GET /api/notifications` as that user — expect the notification present, `read: false`.
3. `POST /api/notifications/{id}/read` — expect `read: true`.
4. As a different, uninvolved user, `GET /api/notifications` — expect this notification absent
   (FR-003).

## Validation Scenario 2 — Email delivery and localization (User Story 2)

1. Trigger a password-reset event (002) for a user with `pt-BR` preference — expect an email sent
   with pt-BR content.
2. Repeat for a user with no language preference — expect the default-language template used.
3. Inspect the rendered email content — expect no token/secret substring present (FR-006).

## Validation Scenario 3 — Failure resilience (User Story 3)

1. Configure/mock SMTP to fail (simulating the existing adapter's `return False` path).
2. Trigger any notification-worthy event — expect the in-app `Notification` still created and
   visible (Scenario 1 step 2 still passes).
3. Inspect `NotificationDelivery` for that notification — expect `status: failed`, a non-secret
   `failure_reason`.

## Validation Scenario 4 — Preferences (User Story 4)

1. `PUT /api/notifications/preferences/collaboration` with `{ "email_enabled": false }`.
2. Trigger a collaboration event — expect the in-app notification created, but no email sent
   (`NotificationDelivery.status: skipped_by_preference`).
3. Trigger a password-reset event for the same user — expect an email sent regardless (FR-011).
4. Attempt `PUT .../preferences/password_reset` (a security-sensitive category) — expect 400
   `category_not_configurable`.

## Expected Outcome

All scenarios pass with zero notifications lost to email failure, zero secrets in any template
output, and zero security-sensitive email ever skipped due to a preference setting.
