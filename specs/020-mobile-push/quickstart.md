# Quickstart: Mobile Push

## Prerequisites

- 017's `Notification`/`NotificationDelivery`/`NotificationPreference` design artifacts available.
  018's mobile app foundation available. A mocked `PushNotificationPort` for test isolation (no
  live FCM send).

## Validation Scenario 1 — Device registration and revocation (User Story 1)

1. As an authenticated mobile user, `POST /api/notifications/devices` with a captured push token —
   expect `status: active`.
2. `POST /api/notifications/devices` again with the same token — expect the same row refreshed, not
   duplicated.
3. Register a second device (different token, same user) — expect an independent second
   `DeviceRegistration` row (FR-003).
4. `DELETE /api/notifications/devices/{id}` for the first device (simulating sign-out) — expect
   `status: revoked`.

## Validation Scenario 2 — Push delivery and deep link (User Story 2)

1. With a mocked `PushNotificationPort` capturing sends, trigger a 013 `ApprovalRequest` creation
   naming a user (with an active `DeviceRegistration` and push enabled) as eligible approver.
2. Inspect the mock's captured send — expect one push per active `DeviceRegistration`, containing a
   `deep_link` payload pointing at the specific `ApprovalRequest` (FR-010).
3. Inspect `NotificationDelivery` — expect one row per device with `channel: push` (data-model.md
   fan-out note).
4. Disable push preference for the event's category — repeat step 1 — expect no push captured, but
   the in-app `Notification` still created (FR-006, FR-011).

## Validation Scenario 3 — Failure isolation and token invalidation (User Story 3)

1. Configure the mock `PushNotificationPort` to fail (generic failure) for a send — expect the
   in-app `Notification` and any email `NotificationDelivery` for the same event unaffected (FR-007).
2. Configure the mock to return an invalid-token failure — expect the targeted `DeviceRegistration`
   transition to `status: invalid`.
3. Trigger another event for the same user/device — expect no further send attempt to the now-
   invalid registration (FR-008).

## Validation Scenario 4 — Tenant isolation and Project-scoped preference

1. As a user with no access to Project X, trigger a Project X event naming a different user as
   recipient — expect zero push captured for the access-lacking user (FR-013).
2. Set a Project-scoped preference disabling push for Project A only — trigger events in Project A
   and Project B for the same user — expect push skipped for A, delivered for B (FR-011).

## Expected Outcome

All scenarios pass with zero pushes delivered to a revoked/invalid device, zero push-adapter
failures affecting in-app/email outcomes, zero FCM/APNs-specific code outside the adapter module,
and zero cross-tenant push delivery.
