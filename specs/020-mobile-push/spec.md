# Feature Specification: Mobile Push

**Feature Branch**: `020-mobile-push`

**Created**: 2026-08-14

**Status**: Draft

**Input**: User description: "Implement device registration and push notification delivery behind
a replaceable push adapter. Sources: PRD §21 (Notifications — push mobile is a named channel;
notification routing abstracted through NotificationPort; initial push architecture assumes Apprise
as notification adapter with FCM as mobile delivery path, subject to implementation validation),
§19/§17 area (adapter-based, vendor-independent design, Constitution VII), Constitution XI
(security by default), XII (auditability). In scope: device token registration/revocation,
PushNotificationPort (a new port alongside 017's existing NotificationPort/email-focused
interface), Apprise-based adapter assumption documented and replaceable, FCM/APNs-compatible
delivery path as supported by the adapter, notification deep links, per-user/project notification
preferences (extends 017's NotificationPreference), delivery audit/failure handling. Out of scope:
custom push provider infrastructure, marketing push campaigns. Dependencies:
017-notification-center-email, 018-mobile-foundation (both prepared this session, provisional
pending human review). Extends 017's notifications module and 017's centralized
create_notification.py entry point with a second delivery channel (push, alongside email) rather
than building a parallel notification system — reuses 017's Notification/NotificationDelivery/
NotificationPreference model, adding push as a NotificationDelivery.channel value and a device
registration table. This is the first feature to actually use the apprise dependency (present
since 001, explicitly deferred by 017's research.md Decision 1 as reserved for this feature's push
channel)."

## Clarifications

### Session 2026-08-14

- Q: PRD §21 names FCM as the mobile push delivery path but doesn't mention APNs (iOS) explicitly — should iOS get a separate native APNs path, or is FCM (which reaches iOS via Firebase's own APNs-backed SDK) the sole delivery path for both platforms at launch? → A: FCM for both platforms. Single delivery path per PRD §21's literal wording; Firebase handles iOS delivery via APNs internally, so no second vendor integration is added by this feature.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mobile device registers to receive push notifications (Priority: P1)

When a user grants push-notification permission on the mobile app (018), the app registers the
device's push token with the backend, associating it with the authenticated user.

**Why this priority**: Nothing else in this feature has meaning without a registered device token —
delivery, preferences, and revocation all depend on this foundation.

**Independent Test**: Can be fully tested by a user granting push permission on a test device and
confirming a `DeviceRegistration` record is created linking their user account to the device token.

**Acceptance Scenarios**:

1. **Given** an authenticated mobile user grants push permission, **When** the app obtains a device
   push token, **Then** the backend stores a `DeviceRegistration` linking the token to that user.
2. **Given** a user signs out on a device, **When** sign-out completes, **Then** that device's
   registration is revoked — no further pushes are sent to it (backlog acceptance baseline "revoked
   devices stop receiving pushes").
3. **Given** a user explicitly disables push permission at the OS level, **When** the app detects
   this (on next launch/foreground), **Then** it MUST treat the device registration as no longer
   valid going forward, consistent with respecting the user's platform-level choice.
4. **Given** the same user signed in on multiple devices, **When** each registers, **Then** each
   device has its own independent `DeviceRegistration` — push delivery targets all of the user's
   currently-valid registered devices, not just the most recent.

---

### User Story 2 - User receives a push notification for a relevant event (Priority: P1)

When an event that already triggers an in-app notification (017) occurs for a user with at least
one valid device registration and push enabled in their preferences, the system additionally sends
a push notification via the adapter-based `PushNotificationPort`.

**Why this priority**: Equal priority to Story 1 — this is the feature's core delivery value; a
registration mechanism with no actual push delivery is incomplete.

**Independent Test**: Can be fully tested by triggering a notification-worthy event for a user with
a registered device and confirming a push send is attempted via the adapter, recorded as a
`NotificationDelivery` with `channel: push`.

**Acceptance Scenarios**:

1. **Given** a user with a valid device registration and push enabled for the event's category
   (017's preference model, extended), **When** a notification-worthy event occurs, **Then** the
   system sends a push notification via `PushNotificationPort`, alongside (not instead of) the
   existing in-app notification (017's `Notification` record).
2. **Given** the push adapter is Apprise-based (documented assumption), **When** a push is sent,
   **Then** the underlying vendor (FCM/APNs) is abstracted behind `PushNotificationPort` — no
   FCM/APNs-specific logic exists outside the adapter layer (backlog acceptance baseline "push is
   adapter-based and not coupled to one vendor").
3. **Given** a user's push preference for a category is disabled, **When** an event in that
   category occurs, **Then** no push is sent (though the in-app notification and any email
   delivery per 017 are unaffected) — mirrors 017's FR-010 preference model, extended to a second
   channel.
4. **Given** a push notification, **When** the user taps it, **Then** the app opens directly to the
   relevant content (e.g., the specific approval request or Idea) via a deep link — not just the
   app's default landing screen (backlog acceptance baseline "notification deep links").

---

### User Story 3 - Push delivery failure does not affect other delivery channels (Priority: P1)

When a push send fails (invalid/expired token, adapter error, provider outage), the in-app
notification and any email delivery remain unaffected; the failure is recorded distinctly.

**Why this priority**: Equal priority to Stories 1-2 — this directly extends 017's core resilience
guarantee (in-app notification independent of any single channel's success) to the new push
channel; without it, a push failure could undermine the reliability guarantee 017 already
established for email.

**Independent Test**: Can be fully tested by simulating a push adapter failure and confirming the
in-app notification and any email delivery remain fully intact, with the push failure recorded
distinctly.

**Acceptance Scenarios**:

1. **Given** an event triggering both in-app, email, and push delivery, **When** the push send
   fails, **Then** the in-app `Notification` and email `NotificationDelivery` outcomes are
   completely unaffected (backlog acceptance baseline "failure does not remove in-app
   notification," extending 017's FR-007 to the push channel specifically).
2. **Given** a push failure due to an invalid/expired device token, **When** detected, **Then** the
   system MUST mark that `DeviceRegistration` as invalid, preventing repeated failed attempts
   against a token that will never succeed again (consistent with the backlog's revocation
   acceptance baseline).
3. **Given** a recorded push delivery failure, **When** inspected, **Then** it is distinguishable
   from a successful push and from email/in-app outcomes, auditable without exposing push
   provider credentials.

---

### Edge Cases

- What happens when a user has zero registered devices (never granted push permission, or all
  devices revoked)? Push delivery is simply skipped for that user — no error, no retry, consistent
  with 017's "no relevant reason to notify" framing applied to "no valid delivery target" here.
- What happens when the Apprise-based adapter itself needs replacing with a different push
  provider in the future (backlog: "documented and replaceable")? This feature's
  `PushNotificationPort` interface is the abstraction boundary — a future feature could swap the
  underlying adapter implementation without this feature's domain/application logic changing,
  mirroring 001/017's `NotificationPort`/`SmtpNotificationAdapter` precedent exactly. Any
  replacement adapter MUST satisfy the same `PushNotificationPort` contract (FR-004a) — this is
  what makes the swap safe without touching calling code.
- What happens when a device is revoked (sign-out) or marked invalid (bad token), and the same
  physical device later re-registers with a fresh token? Re-registration always creates or refreshes
  a row to `active` (FR-001 is idempotent per `(user_id, push_token)` — see data-model.md) — a prior
  `revoked`/`invalid` row for an old token is simply superseded by the new row for the new token; a
  revoked/invalid row itself never transitions back to `active` in place, since a token itself is
  either currently valid or it is not.
- What happens when a user's Project access is revoked in the gap between a notification-worthy
  event occurring and the push send actually being attempted? The send-time access check governs
  (FR-013) — access is re-evaluated at send time, not cached from event time, mirroring 014's
  grant-revoked-mid-read precedent: a push is only ever sent if the recipient still has legitimate
  access at the moment of sending.
- What happens to a deep link (User Story 2 scenario 4) when the referenced entity no longer exists
  or the user has lost access to it by the time they tap the notification (e.g., removed from the
  Project)? The app's normal navigation/RBAC handling (018/019's existing error-state precedent)
  applies — the deep link attempts navigation, and the destination screen's own existing access
  check (a 404, non-enumerating) governs what the user actually sees, not a new mechanism this
  feature builds.
- What happens when the same event would push to a user's multiple registered devices? All
  currently-valid devices for that user receive the push (User Story 1 scenario 4) — this is not a
  duplicate-notification problem (017's FR-013 dedup applies to the underlying `Notification`
  record, one per user per event; delivery to multiple devices of the SAME notification is expected
  fan-out, not a duplicate).
- What happens when push preferences are configured per-Project (backlog: "per-user/project
  notification preferences") versus 017's existing per-user/per-category model? This feature
  extends preferences with an optional Project-scoping dimension specifically for push (a user might
  want push for Project A's events but not Project B's) — this is additive to 017's existing
  category-based model, not a replacement of it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow the mobile app to register a device's push token, associated
  with the authenticated user, creating a `DeviceRegistration`.
- **FR-002**: The system MUST revoke a device's registration on sign-out, and MUST support explicit
  revocation when the OS-level push permission is detected as disabled (User Story 1 scenarios 2-3).
- **FR-003**: A user with multiple registered devices MUST have each tracked independently — push
  delivery targets all of a user's currently-valid registrations (User Story 1 scenario 4).
- **FR-004**: The system MUST provide a `PushNotificationPort` interface abstracting the underlying
  push vendor (FCM/APNs) — no vendor-specific logic MAY exist outside the adapter implementing this
  port (Constitution VII, backlog acceptance baseline "push is adapter-based and not coupled to one
  vendor").
- **FR-005**: The initial adapter implementing `PushNotificationPort` MUST use Apprise (the
  already-present, previously-unused dependency), explicitly documented as a replaceable choice, not
  a hard architectural commitment (Edge Cases).
- **FR-005a**: The initial adapter MUST deliver to both Android and iOS via a single delivery path
  (FCM), per Clarifications — no separate native APNs integration exists in this feature; iOS
  delivery is handled by FCM's own APNs-backed mechanism internally to the adapter.
- **FR-004a**: Any adapter implementing `PushNotificationPort` — the initial one or a future
  replacement — MUST satisfy the same interface contract; calling code (domain/application layers)
  MUST NOT change when the adapter implementation changes (Edge Cases).
- **FR-006**: When a notification-worthy event occurs for a user with a valid device registration
  and push enabled for that event's category/Project (extended preference model), the system MUST
  send a push notification via `PushNotificationPort`, in addition to (never instead of) the
  existing in-app notification (017).
- **FR-007**: A push send failure — including a partial failure where only some of a user's
  multiple registered devices fail while others succeed — MUST NOT affect the in-app `Notification`
  or any email `NotificationDelivery` outcome for the same event, and one device's push failure
  MUST NOT affect another device's push delivery for the same event — each channel and each
  targeted device is an independent tracked outcome (User Story 3 scenario 1, extending 017's
  FR-007/FR-008 to a third channel, data-model.md's per-device `NotificationDelivery` fan-out).
- **FR-008**: A push failure attributable to an invalid/expired device token MUST mark that
  `DeviceRegistration` as invalid, preventing further attempts against it (User Story 3 scenario 2,
  backlog acceptance baseline "revoked devices stop receiving pushes").
- **FR-009**: A push delivery outcome MUST be recorded distinctly from email/in-app outcomes,
  inspectable for troubleshooting without exposing push provider credentials (User Story 3 scenario
  3, Constitution XII).
- **FR-010**: A tapped push notification MUST deep-link the mobile app directly to the relevant
  content, not merely open to a default screen (User Story 2 scenario 4).
- **FR-011**: The system MUST extend 017's `NotificationPreference` model with push-channel and
  optional Project-scoped preferences, additive to the existing per-user/per-category model (Edge
  Cases) — a user with no explicit push preference set MUST receive the same safe default 017
  already established (enabled, per 017's FR-012). When both a Project-scoped preference and a
  category-level default preference exist for the same user/category, the Project-scoped preference
  MUST take precedence for events in that Project (data-model.md Resolution order) — this is the
  sole precedence rule; no other conflict-resolution path exists.
- **FR-012**: Security-sensitive notification categories (017's FR-011, un-disableable for email)
  MUST apply the same un-disableable rule to push where a valid device registration exists — push
  cannot be selectively disabled for these categories any more than email can.
- **FR-013**: The system MUST NOT reveal or deliver push notifications for events outside a user's
  legitimate Project/Organization access — tenant isolation applies to push exactly as it does to
  in-app/email delivery (017's FR-003, backlog acceptance baseline "push respects... tenant
  isolation").
- **FR-014**: The system MUST NOT send push notifications for marketing/campaign purposes — this
  feature's entire scope is transactional/collaboration-event-driven delivery (explicit non-goal).

### Key Entities

- **DeviceRegistration**: Belongs to exactly one User. Has a platform-specific push token, device
  platform (iOS/Android), valid/invalid state (FR-008), registered/revoked timestamps.
- **NotificationDelivery** (extends 017's existing entity): `channel` enum gains a `push` value
  (017's data-model.md deliberately scoped `channel` to `email`-only, anticipating this addition —
  "not added here to avoid speculative schema" is now resolved by this feature's actual need).
- **NotificationPreference** (extends 017's existing entity): Gains an optional
  `project_id`-scoping dimension and applies to the `push` channel in addition to `email` (FR-011).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Zero push-vendor-specific (FCM/APNs) logic exists outside the adapter module
  implementing `PushNotificationPort`, verified by a code-structure test (FR-004, FR-005, SC mirrors
  backlog's core acceptance baseline).
- **SC-002**: 100% of push sends to a revoked or explicitly-disabled device fail to send (zero
  pushes delivered to invalid registrations), verified by a representative test suite (FR-002,
  FR-008, SC mirrors backlog's core acceptance baseline).
- **SC-003**: 100% of push send failures leave the corresponding in-app notification and email
  delivery outcome unchanged, verified by a representative test suite simulating push failure
  (FR-007, SC mirrors backlog's core acceptance baseline).
- **SC-004**: Zero push notifications are delivered for events outside the recipient's legitimate
  Project/Organization access, verified by a representative negative-path test suite with
  multi-tenant fixtures (FR-013).
- **SC-005**: 100% of tapped push notifications navigate to the correct specific content via deep
  link, verified by a representative test suite (FR-010).

## Assumptions

- This feature extends 017's `notifications` module (not a new module) — `PushNotificationPort` is
  a sibling interface to 017's existing `NotificationPort`, both living under
  `apps/api/src/agenith/notifications/`, consistent with `ARCHITECTURE.md`'s single `notifications`
  module boundary.
- The Apprise-based adapter (FR-005) is the initial implementation per PRD §21's own documented
  assumption ("subject to implementation validation") — this feature does not need a human decision
  to proceed with Apprise, since the PRD itself already names it as the starting assumption and
  explicitly frames it as replaceable, satisfying Constitution VII without requiring this feature to
  re-litigate the choice.
- Device token registration happens from the mobile app (018) — this feature adds the mobile-side
  registration UI/flow (permission request, token capture, API call) alongside the backend
  `DeviceRegistration`/`PushNotificationPort` work; it is a combined backend+mobile feature, unlike
  018/019 (mobile-only) or 010-017 (backend-only).
- This feature builds on 017/018's patterns as provisional dependencies (both prepared this session
  pending human review) — if human review of either materially changes the notification data model
  or mobile app foundation, this feature requires revalidation.
- "Per-project" preference scoping (FR-011) is additive, optional granularity — a user who never
  sets a Project-specific override continues to be governed by their existing per-category
  preference, consistent with 017's own safe-default precedent.
