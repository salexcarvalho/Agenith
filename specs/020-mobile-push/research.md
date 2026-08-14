# Research: Mobile Push

## Decision 1: Push delivery vendor — Apprise/FCM for both platforms

**Decision**: Use Apprise as the adapter implementing `PushNotificationPort`, targeting FCM as the
single delivery path for both Android and iOS.

**Rationale**: PRD §21 explicitly names this pairing as the initial architecture, "subject to
implementation validation." Firebase Cloud Messaging delivers to iOS devices via its own
APNs-backed SDK internally, so a single adapter integration covers both platforms without this
feature needing a second, direct APNs integration. Confirmed via human clarification (Clarifications
session, 2026-08-14) that no separate native APNs path is required at launch.

**Alternatives considered**:
- *Direct APNs + FCM as two separate adapters*: rejected — doubles the adapter surface this feature
  must build/test, and PRD's framing doesn't call for platform-specific delivery paths.
- *A different push aggregator (e.g., OneSignal)*: rejected — `apprise` is already a present,
  unused-until-now dependency (001), explicitly reserved for this feature by 017's research.md
  Decision 4; introducing a second push-focused dependency would be an unjustified addition per this
  session's "no new dependency unless genuinely justified" discipline.

## Decision 2: Module home — extend `notifications`, do not create a new module

**Decision**: `PushNotificationPort` and its Apprise-based adapter live inside the existing
`apps/api/src/agenith/notifications/` module, as sibling files to `port.py`/`smtp_adapter.py` — not
a new top-level module.

**Rationale**: `ARCHITECTURE.md`'s module list already names `notifications` as owning all
notification channels (in-app, email, push — PRD §21's own channel list). 017 already extended this
module for email; push is the same category of extension, requiring zero `ARCHITECTURE.md` changes
(unlike 014's `speckit` module addition).

**Alternatives considered**:
- *New `push` module*: rejected — would fragment a single conceptual capability
  (notification delivery) across two modules for no architectural benefit; `notifications` was
  designed from 001 onward to be channel-agnostic (`NotificationPort` already named generically, not
  `EmailPort`).

## Decision 3: Port design — separate `PushNotificationPort`, not a `NotificationPort` extension

**Decision**: Introduce `PushNotificationPort` as a distinct interface, not an added method on the
existing `NotificationPort`.

**Rationale**: `NotificationPort.send_email(to, subject, body) -> bool` (001/017) has an
email-shaped signature (subject/body as strings). Push notifications carry a different shape
(title, body, deep-link payload, target device token) and a different failure mode (invalid-token
detection, FR-008) that email delivery does not have. Keeping them as separate port interfaces
avoids forcing a shared signature that fits neither well, and matches 013's decoupling precedent
(single-purpose interfaces composed by callers, not one interface trying to do multiple jobs).

**Alternatives considered**:
- *Single `NotificationPort` with a `send_push` method added*: rejected — would require every
  existing/future email-only adapter implementation to also implement push (or stub it), coupling
  two independently-evolving concerns.

## Decision 4: Device registration lifecycle — explicit revoke, not TTL-only expiry

**Decision**: `DeviceRegistration` is explicitly revoked on sign-out and marked invalid on a
detected push-send failure (invalid/expired token) — no separate time-based expiry job is
introduced by this feature.

**Rationale**: The backlog's acceptance baseline is "revoked devices stop receiving pushes," which
is satisfied by event-driven revocation (sign-out) and failure-driven invalidation (bad token
response from the adapter) — both are precise, immediate signals. A TTL-based expiry would add a
background job/scheduler this feature does not otherwise need, and PRD does not call for one.

**Alternatives considered**:
- *Time-based token expiry (e.g., 90-day TTL)*: rejected — no PRD requirement, would require new
  background-job infrastructure not otherwise needed, and push tokens are already invalidated
  reactively via the adapter's failure response.

## Decision 5: No new dependency beyond `apprise` (already present)

**Decision**: No new package is added to `apps/api/pyproject.toml`. `apprise` (already present)
becomes used for the first time. Mobile-side work uses `expo-notifications`, already implied by
018's Expo-first stack (`docs/architecture/MOBILE.md`).

**Rationale**: Consistent with this session's "no new dependency unless genuinely justified"
discipline (only 010's `cryptography` was a genuine new addition through feature 019). `apprise`
was added in 001 specifically anticipating this feature (per 017's research.md Decision 4 note).

**Alternatives considered**: None seriously — the dependency question was already resolved by 001/
017's forward-looking design; this feature simply activates what was already provisioned.
