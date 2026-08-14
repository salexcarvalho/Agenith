# Implementation Plan: Mobile Push

**Branch**: `020-mobile-push` | **Date**: 2026-08-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/020-mobile-push/spec.md`

## Summary

Extends the existing `notifications` backend module (017's `Notification`/`NotificationDelivery`/
`NotificationPreference`, and 001's `NotificationPort`/`SmtpNotificationAdapter` sibling pattern)
with a second delivery channel: `PushNotificationPort` (a new port, parallel to `NotificationPort`,
not a modification of it) and an Apprise-based adapter implementing it. Adds `DeviceRegistration`
(device push tokens per user), extends `NotificationDelivery.channel` with a `push` value (017's
data-model.md deliberately reserved this), and extends `NotificationPreference` with push-channel
and optional Project-scoped preferences. Adds mobile-side (018/019) device registration flow and
deep-link handling. This is the first feature to actually use the `apprise` dependency (present
since 001, explicitly unused by every feature through 019).

## Technical Context

**Language/Version**: Python 3.13 (backend), TypeScript/React Native + Expo (mobile, per 018) —
both unchanged.

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, `apprise` (already present, first actual
use — provides the FCM-backed push send capability per Clarifications' FCM-for-both-platforms
decision), Expo push-token APIs (`expo-notifications`, mobile-side, consistent with 018's
Expo-first stack).

**Storage**: PostgreSQL — 1 new table (`DeviceRegistration`); `NotificationDelivery.channel` enum
extended with `push`; `NotificationPreference` extended with `project_id` (nullable) and `push`
applicability. No Redis usage — device registrations and delivery outcomes are durable, auditable
records, not ephemeral (consistent with 017's precedent).

**Testing**: pytest + FastAPI TestClient (backend) with a test push-adapter capture/mock (no live
FCM send in the test suite, consistent with 010/011/016/017's no-live-vendor-call precedent);
Jest + React Native Testing Library (mobile, reusing 018/019's pattern) for device registration flow
and deep-link handling.

**Target Platform**: Linux server (Docker Compose, backend) + iOS/Android (mobile, via 018's Expo
app) — no Web UI work (push registration/receipt is inherently a mobile-only concern; Web already
receives in-app/email per 017).

**Project Type**: Combined backend + mobile feature — the first feature this session to span both
(018/019 were mobile-only consuming pre-existing backend contracts; 020 adds new backend surface
AND mobile UI, since device tokens must be captured client-side).

**Performance Goals**: No new performance target — push send is bounded by the adapter's own
timeout behavior (mirrors 017's SMTP-adapter-owns-its-timeout precedent); a push failure must not
block or delay the in-app/email delivery paths (FR-007).

**Constraints**: FR-004/FR-005 require zero FCM/APNs-specific logic outside the adapter module
implementing `PushNotificationPort` — this shapes the module boundary (domain/application layers
call only the port interface, never an Apprise or FCM type directly). FR-007 requires push failure
be fully isolated from email/in-app outcomes — mirrors 017's FR-007/FR-008 write-ordering: create/
attempt each channel's delivery independently, record each outcome independently, no channel's
failure short-circuits another. `send_push_notification` is invoked synchronously from
`create_notification`'s call site, in the same request as email delivery (011/016/017's established
synchronous-call precedent this session — no worker queue exists yet and none is introduced here);
a slow/failed push adapter call cannot block the response beyond the adapter's own timeout, mirroring
017's SMTP-adapter-owns-its-timeout design exactly.

**Scale/Scope**: Extends the existing `notifications` module (no new top-level module) —
`PushNotificationPort` and its adapter live alongside `port.py`/`smtp_adapter.py`, matching
`ARCHITECTURE.md`'s already-named module list exactly (no architecture change needed).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | FCM-vs-APNs delivery-path decision made via human AskUserQuestion (Clarifications) |
| III | Human-in-the-loop is a domain primitive | N/A | Not applicable — this feature delivers information, not actions requiring approval |
| IV | Tenant and project isolation | Pass | FR-013 restricts push delivery to legitimately-relevant users only, mirrors 017's FR-003/FR-017 |
| V | API-first architecture | Pass | Device registration/revocation exposed via a versioned backend API, consumed by mobile |
| VI | Modular monolith before microservices | Pass | Extends `notifications`, matching `docs/architecture/ARCHITECTURE.md` (verified, no change needed) |
| VII | Domain rules do not depend on vendors | Pass | `PushNotificationPort` abstracts the push vendor (FCM) from domain logic, sibling to 001/017's `NotificationPort` |
| VIII | Administrator-governed AI | N/A | No AI in this feature |
| IX | Agents and skills are controlled capabilities | N/A | Not applicable |
| X | Data changes are migration-first | Pass | 1 new table + 2 extended columns via Alembic migration |
| XI | Security by default | Pass | FR-009 no-credential-exposure in delivery records; device tokens are opaque, never logged in plaintext |
| XII | Auditability and traceability | Pass | FR-009 makes push delivery failures inspectable without secret exposure, mirrors 017's FR-008/FR-009 |
| XIII | i18n from first UI implementation | Pass | Push notification copy reuses 017's localized template registry (pt-BR/en-US), no new template system |
| XIV | Accessible light/dark UI | Pass | Mobile permission/preferences UI reuses 018's theme system |
| XV | Docker-first self-hosting | Pass | No new infra; `apprise` already a backend dependency (001), no new service to run |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | Adds `PushNotificationPort` and a new `push` channel value additively — no existing `NotificationPort`/`NotificationDelivery` contract signature changes |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for `DeviceRegistration`/delivery state |
| XIX | Storage is S3-compatible by contract | N/A | No file storage touched |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/020-mobile-push/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/notifications/
├── api/                    # ADDS: device registration/revocation routes, extends preferences
│                           # routes for push+project scoping
├── application/             # ADDS: register_device.py, revoke_device.py,
│                           # send_push_notification.py (wraps PushNotificationPort, writes
│                           # NotificationDelivery with channel=push regardless of outcome,
│                           # mirrors 017's send_email_notification.py exactly), invalidates
│                           # DeviceRegistration on token-failure (FR-008)
├── domain/                  # ADDS: DeviceRegistration entity, extends NotificationPreference
│                           # (project_id, push applicability), extends NotificationDelivery
│                           # channel enum with `push`
├── infrastructure/           # ADDS: DeviceRegistration table/repository, extends
│                           # NotificationDelivery/NotificationPreference migrations
├── port.py                  # (existing, 001/017 — unchanged)
├── smtp_adapter.py           # (existing, 001/017 — unchanged)
├── push_port.py              # NEW: PushNotificationPort interface (FR-004)
└── apprise_push_adapter.py   # NEW: Apprise-based adapter implementing PushNotificationPort (FR-005)

apps/api/tests/notifications/
└── (extends 017's test directory with push-specific test files)

apps/api/migrations/versions/
└── <rev>_mobile_push_tables.py

apps/mobile/src/notifications/
├── api.ts                   # NEW: calls device registration/revocation/preferences endpoints
├── registerDevice.ts         # NEW: requests OS push permission, captures token, calls api.ts
└── deepLink.ts               # NEW: maps a received push payload to an in-app navigation target

apps/mobile/app/
└── (extends existing screens with permission-request flow, per 018's app/ structure)
```

**Structure Decision**: Extends the existing `notifications` module exactly as 017 planned for it
(017's research.md Decision 4 explicitly reserved `apprise` for this feature). `push_port.py` and
`apprise_push_adapter.py` are new, standalone files — zero changes to `port.py`/`smtp_adapter.py`
(017's precedent: adding a sibling capability without touching the existing one). Mobile-side work
lives under `apps/mobile/src/notifications/`, a new source directory within 018's existing app
structure (018/019 established `src/<domain>/api.ts` as the calling convention this reuses).

## Testing Strategy

Per Constitution IV/XI/XII and FR-004/FR-007/FR-008/FR-013, tests are required. Minimum scenarios
beyond standard positive-path CRUD:

1. **Adapter isolation (code-structure test)**: no FCM/APNs-specific symbol or import appears
   outside `apprise_push_adapter.py` (FR-004, FR-005, SC-001).
2. **Push failure does not affect other channels**: a simulated push-adapter failure still results
   in an unchanged in-app `Notification` and email `NotificationDelivery` outcome for the same event
   (FR-007, SC-003, mirrors 017's Testing Strategy item 1 exactly, extended to a third channel).
3. **Invalid token invalidates registration**: a simulated invalid/expired-token push failure marks
   the corresponding `DeviceRegistration` invalid, and a subsequent send attempt to that
   registration is skipped, not retried (FR-008, SC-002).
4. **Revoked device receives nothing**: a device revoked via sign-out (FR-002) receives zero pushes
   for events occurring after revocation (SC-002).
5. **Tenant/access isolation for push**: a user cannot receive a push for an event belonging to a
   Project/Organization they do not have legitimate access to (FR-013, SC-004, mirrors 017's Testing
   Strategy item 8).
6. **Preference respected, including Project-scoping**: a user with push disabled for a specific
   Project does not receive push for that Project's events, while still receiving push for other
   Projects (FR-011).
7. **Security-sensitive push cannot be disabled**: mirrors 017's FR-011/Testing Strategy item 3,
   extended to the push channel (FR-012).
8. **Deep link resolves to correct content**: a tapped push notification's payload maps to the
   correct specific screen/entity, not a default landing screen (FR-010, SC-005).
9. **Multi-device fan-out**: a user with 2+ valid device registrations receives the push on all of
   them for a single event (User Story 1 scenario 4).

## Complexity Tracking

*No violations — table omitted.*
