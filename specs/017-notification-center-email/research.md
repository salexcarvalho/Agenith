# Research: Notification Center & Email

## Decision 1: Extend, don't replace, 001's `NotificationPort`/`SmtpNotificationAdapter`

**Decision**: `port.py` and `smtp_adapter.py` remain unchanged. This feature's
`send_email_notification.py` calls `NotificationPort.send_email(to, subject, body)` exactly as it
exists today.

**Rationale**: Direct source inspection confirmed both files are already functional (not
placeholders like 005's i18n scaffold or 008's pre-008 `StoragePort`) — a working SMTP send with
proper timeout/TLS/auth handling and a clean `False`-on-failure contract. PRD §19's Apprise mention
is a forward-looking note about the *push* channel's likely architecture (020), not a retroactive
requirement to migrate the already-correct email path.

**Alternatives considered**: Migrating `smtp_adapter.py` to wrap Apprise now, "for consistency" with
the eventual push adapter — rejected as unnecessary churn to a working component, and as scope creep
beyond what this feature's own sources (PRD §21, the backlog brief) actually require.

## Decision 2: Centralized `create_notification.py` as the single entry point

**Decision**: Every triggering feature (003/004/013) calls one function,
`create_notification.py`, rather than each writing directly to the `Notification` table.

**Rationale**: FR-013's exactly-once-per-user-per-event guarantee is much easier to enforce
correctly in one place than to trust every caller to deduplicate independently — mirrors 012's
Decision 3 (centralize usage-record timing in `gateway.py` rather than per-adapter) applied to a
different cross-cutting concern.

**Alternatives considered**: Each triggering module (003/004/013) writing its own notification rows
directly — rejected as distributing a subtle correctness requirement (deduplication) across
multiple call sites with no single place to verify it holds.

## Decision 3: Templates are code-defined, not database-editable

**Decision**: `templates.py` holds a Python dict/registry mapping (event_type, language) → template
content, loaded at startup — no `NotificationTemplate` database table.

**Rationale**: Mirrors 010's `provider_registry.py` and 012's `catalog.py` precedent — templates are
a versioned, code-reviewed asset (Constitution XX, documentation/config evolves with the system
through normal code review), not runtime-editable content requiring its own admin UI and audit
surface that no acceptance scenario in this feature actually requests.

**Alternatives considered**: A database-backed, admin-editable template system — rejected as
building a content-management capability no requirement calls for; templates changing requires a
code change and deploy, which is an acceptable, simpler operational model at this feature's scope.

## Decision 4: No new dependency

**Decision**: No new backend or frontend package is introduced. `apprise` remains present (001) but
unused by this feature.

**Rationale**: The existing `smtplib`-based adapter is sufficient and already correct (Decision 1).
Template rendering is plain Python string formatting, consistent with 015's Decision 4 precedent
(no templating-engine dependency needed for structural text at this scope).

**Alternatives considered**: N/A — no candidate dependency met a genuine unmet need.
