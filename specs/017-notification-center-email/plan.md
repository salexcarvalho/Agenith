# Implementation Plan: Notification Center & Email

**Branch**: `017-notification-center-email` | **Date**: 2026-08-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/017-notification-center-email/spec.md`

## Summary

Extends the existing `notifications` backend module (001's `NotificationPort`/
`SmtpNotificationAdapter`, verified functional) with `Notification` (in-app inbox),
`NotificationDelivery` (email attempt tracking, independent of read state), and
`NotificationPreference`. Adds localized (pt-BR/en-US) email templates. Notification-worthy events
originate from 003 (tenancy), 004 (invitations/RBAC), and 013 (approval requests) — this feature
subscribes to those events via direct application-layer calls (mirroring 015/016's pattern of
calling other modules' functions without modifying them), not a new event-bus.

## Technical Context

**Language/Version**: Python 3.13 (backend), TypeScript/React 18+ (frontend Web) — both unchanged.

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, existing `smtplib`-based
`SmtpNotificationAdapter` (all reused). No new dependency — `apprise` remains an unused-by-this-
feature dependency already present (001), reserved for 020's future push channel per PRD §19's own
framing; this feature does not need to introduce it for email.

**Storage**: PostgreSQL — 3 new tables: `Notification`, `NotificationDelivery`,
`NotificationPreference`. No Redis usage — notifications are durable, user-facing records, not
ephemeral.

**Testing**: pytest + FastAPI TestClient (backend, reusing 002-016's pattern) with a test SMTP
capture/mock (no live SMTP send in the test suite, consistent with 010/011/016's no-live-vendor-
call precedent); Vitest + React Testing Library (frontend, reusing 005/009/012's pattern).

**Target Platform**: Linux server (Docker Compose, backend) + browser (Web, notification inbox/
preferences UI) — both unchanged.

**Project Type**: Web application feature — both backend API and frontend Web UI required (inbox
and preferences are inherently interactive).

**Performance Goals**: No new performance target — notification creation is a normal write, email
send is bounded by the existing adapter's 10-second SMTP timeout (already coded in
`smtp_adapter.py`).

**Constraints**: FR-007 requires in-app notification creation be unconditional on email success —
this shapes the write ordering (create `Notification` first, attempt email second, record
`NotificationDelivery` regardless of outcome). FR-006 requires template rendering never interpolate
secret values — templates receive only pre-sanitized display data, never raw tokens/credentials.

**Scale/Scope**: Extends the existing `notifications` module rather than creating a new one —
matches `ARCHITECTURE.md`'s already-named module list exactly (no architecture change needed, unlike
014/015).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | N/A | No AI/agent involvement in this feature |
| III | Human-in-the-loop is a domain primitive | N/A | Not applicable — this feature delivers information, not actions requiring approval |
| IV | Tenant and project isolation | Pass | FR-003/FR-017 restrict notification creation/visibility to legitimately-relevant users only |
| V | API-first architecture | Pass | Inbox/preferences UI consumes a versioned backend API |
| VI | Modular monolith before microservices | Pass | Extends `notifications`, matching `docs/architecture/ARCHITECTURE.md` (verified, no change needed) |
| VII | Domain rules do not depend on vendors | Pass | `NotificationPort` already abstracts the email vendor (SMTP) from domain logic (001's existing design) |
| VIII | Administrator-governed AI | N/A | No AI in this feature |
| IX | Agents and skills are controlled capabilities | N/A | Not applicable |
| X | Data changes are migration-first | Pass | 3 new tables via Alembic migration |
| XI | Security by default | Pass | FR-006 no-secrets-in-payload, FR-011 security-sensitive-cannot-be-disabled |
| XII | Auditability and traceability | Pass | FR-008/FR-009 make delivery failures inspectable without secret exposure |
| XIII | i18n from first UI implementation | Pass | This feature is a direct implementation of localized templates (FR-005), reusing 005's locale infrastructure |
| XIV | Accessible light/dark UI | Pass | Inbox/preferences UI reuses 005's theme system |
| XV | Docker-first self-hosting | Pass | No new infra; SMTP already configured via `Settings` (001) |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | Extends `notifications`' existing `NotificationPort` interface additively (no signature change to `send_email`) |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for notification/delivery/preference state |
| XIX | Storage is S3-compatible by contract | N/A | No file storage touched |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/017-notification-center-email/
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
├── api/                 # ADDS: routes for inbox list/mark-read, preferences get/set
├── application/          # ADDS: create_notification.py (the single entry point every triggering
│                        # feature calls — enforces FR-013's exactly-once guarantee), send_email_
│                        # notification.py (wraps NotificationPort, writes NotificationDelivery
│                        # regardless of outcome, FR-007/FR-008), mark_read.py, set_preferences.py
├── domain/               # ADDS: entities.py (Notification, NotificationDelivery,
│                        # NotificationPreference), templates.py (localized template registry,
│                        # pt-BR/en-US, FR-005/FR-016's fallback logic), errors.py
├── infrastructure/       # ADDS: models.py (3 tables), repository.py
├── port.py               # (existing, 001 — unchanged, NotificationPort interface)
└── smtp_adapter.py       # (existing, 001 — unchanged, SmtpNotificationAdapter)

apps/api/tests/notifications/

apps/api/migrations/versions/
└── <rev>_notifications_tables.py

apps/web/src/features/notifications/
├── NotificationInbox.tsx
├── NotificationPreferencesPanel.tsx
└── i18n/messages.ts
```

**Structure Decision**: Extends the existing `notifications` module and its already-correct
`port.py`/`smtp_adapter.py` (no changes to either file — the abstraction already supports this
feature's needs). `create_notification.py` is the single call-site every other module (003/004/013)
invokes, centralizing FR-013's exactly-once enforcement in one place (mirroring 012's Decision 3
precedent: centralize timing-sensitive logic in one function rather than trusting every caller to
replicate it correctly).

## Testing Strategy

Per Constitution XI/XII/XIII and FR-006/FR-007/FR-011/FR-013, tests are required. Minimum scenarios
beyond standard positive-path CRUD:

1. **Notification creation independent of email outcome**: a simulated SMTP failure still results in
   a created, visible in-app `Notification` (FR-007, SC-003, reusing the existing adapter's
   `return False` contract directly in the test).
2. **No-secrets-in-payload**: rendered email templates for every event type never contain a token/
   password/credential substring (FR-006, SC-002).
3. **Security-sensitive delivery cannot be disabled**: a user who disables all email preferences
   still receives password-reset/email-verification emails (FR-011, SC-001).
4. **Exactly-once notification per overlapping relevance**: a user who is both a Project member and
   the specific approval-eligible approver for the same event receives exactly one notification, not
   two (FR-013, SC-004).
5. **Localized template fallback**: a missing template for a language falls back to the default
   language, never fails to send (FR-016).
6. **Content snapshot independence**: a notification referencing a later-archived Idea/Task remains
   fully readable (FR-014).
7. **Preference default safety**: a user with no preferences set receives email for all
   non-security-sensitive categories (the safe default), not silently none (FR-012).
8. **Tenant/user isolation**: a user cannot read another user's notifications or preferences
   (FR-017, SC-005).

## Complexity Tracking

*No violations — table omitted.*
