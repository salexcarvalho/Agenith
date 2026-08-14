# Feature Specification: Notification Center & Email

**Feature Branch**: `017-notification-center-email`

**Created**: 2026-08-14

**Status**: Draft

**Input**: User description: "Implement in-app notifications and SMTP email delivery for
collaboration, security and approval events. Sources: PRD §21 (Notifications — channels: in-app,
email/SMTP, push mobile [020's scope]; routing abstracted through `NotificationPort`; initial push
architecture assumes Apprise with FCM, subject to validation — push-specific, not this feature's
email channel), Constitution XI (security by default), XII (auditability), XIII (i18n from first UI
implementation). In scope: notification inbox, read/unread state, notification preferences
baseline, SMTP adapter (extends 001's already-functional `NotificationPort`/`SmtpNotificationAdapter`
— verified via direct code read, not assumed), email verification/reset/invite/approval
notifications, retry/failure status, localized templates pt-BR/en-US. Out of scope: Slack/Teams/
Discord, mobile push (020), marketing campaigns. Dependencies: 002-identity-auth (already
implemented), 003-organization-workspace-project, 004-rbac-membership-invitations,
013-approval-engine (003/004/013 prepared this session, provisional pending human review). Extends
001's existing `apps/api/src/agenith/notifications/{port.py,smtp_adapter.py}` rather than replacing
them (verified functional, not a placeholder, unlike 005/008's inert scaffolds) — no migration to
Apprise for the email channel, since PRD §19's Apprise/FCM mention is specifically about the future
mobile push architecture (020), not email."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - User receives an in-app notification for a relevant event (Priority: P1)

When an event relevant to a user occurs (e.g., an invitation requiring their action per 004, an
approval request per 013, a comment mentioning them), the system creates an in-app
`Notification` record they can see in their notification inbox, marked unread until they view it.

**Why this priority**: Nothing else in this feature has meaning without notifications actually being
created and viewable — email delivery, preferences, and read state all depend on this foundation.

**Independent Test**: Can be fully tested by triggering a notification-worthy event (e.g., a
pending approval request) and confirming the target user's inbox shows a new unread notification
with correct content.

**Acceptance Scenarios**:

1. **Given** an event relevant to a user (e.g., 013 creates an `ApprovalRequest` naming them an
   eligible approver), **When** it occurs, **Then** an in-app `Notification` is created for that
   user, unread by default.
2. **Given** a user's notification inbox, **When** they view it, **Then** they see their
   notifications ordered by recency, each indicating read/unread state.
3. **Given** an unread notification, **When** the user views its detail (or marks it explicitly),
   **Then** it transitions to read.
4. **Given** a user without access to a Project/Organization an event occurred in, **When** that
   event fires, **Then** no notification is created for them — notifications only ever go to users
   with a legitimate reason to know (their own invitation, their own approval-eligibility, etc.), not
   broadcast to everyone with theoretical visibility.

---

### User Story 2 - User receives email delivery for security-sensitive and collaboration events (Priority: P1)

For events classified as security-sensitive (e.g., password reset, email verification) or
collaboration-relevant (invitation, approval request), the system additionally sends an email via
the SMTP adapter, using a localized template matching the recipient's language preference (005).

**Why this priority**: Equal priority to Story 1 — the backlog's core acceptance baseline
("security-sensitive messages are delivered through configured channel") makes email delivery for
this event class a safety-relevant requirement, not an optional enhancement; a user who never opens
Agenith still needs to receive a password-reset email.

**Independent Test**: Can be fully tested by triggering a security-sensitive event and confirming an
email is sent (via a test SMTP capture) with content in the recipient's configured language.

**Acceptance Scenarios**:

1. **Given** a security-sensitive event (password reset, email verification) or a
   collaboration/approval event, **When** it occurs, **Then** an email is sent via the SMTP adapter
   using a template localized to the recipient's language preference (pt-BR or en-US, per 005).
2. **Given** a recipient with no explicit language preference set, **When** an email is sent,
   **Then** it falls back to a defined default language (mirrors 005's established default-locale
   handling).
3. **Given** an email template, **When** rendered, **Then** it contains no secrets (passwords,
   tokens, API keys, credential values) in its payload — only safe, purpose-appropriate content
   (e.g., a reset link, not a raw token in plain view beyond what the link itself requires) (backlog
   acceptance baseline "no secrets appear in notification payloads").

---

### User Story 3 - Email delivery failure does not lose the notification (Priority: P1)

When SMTP delivery fails (server unreachable, authentication failure, timeout), the in-app
notification (Story 1) still exists and is visible; the system records the email's delivery
failure status distinctly from the notification's read/unread state.

**Why this priority**: Equal priority to Stories 1-2 — this is the feature's core resilience
guarantee (backlog acceptance baseline "email failure does not lose in-app notification"); without
it, an SMTP outage would silently drop notifications entirely, undermining the whole feature's
reliability.

**Independent Test**: Can be fully tested by simulating an SMTP failure (matching the existing
adapter's own `return False`-on-failure contract) and confirming the in-app notification remains
fully intact and visible, with a distinguishable delivery-failure status recorded.

**Acceptance Scenarios**:

1. **Given** an event that triggers both an in-app notification and an email, **When** the SMTP
   send fails, **Then** the in-app `Notification` is created and visible regardless — it is never
   made conditional on email delivery succeeding.
2. **Given** a failed email delivery, **When** recorded, **Then** its failure status is
   distinguishable from a successfully delivered email and from the in-app notification's own
   read/unread state — these are two separate tracked outcomes, not conflated into one.
3. **Given** a failed email delivery, **When** inspected by an administrator, **Then** the failure
   is visible for troubleshooting (consistent with Constitution XII's auditability), without
   exposing SMTP credentials or other secrets in that visibility.

---

### User Story 4 - User configures baseline notification preferences (Priority: P3)

An authenticated user configures a baseline preference (e.g., whether to receive email for
non-security-sensitive collaboration events) that the system respects for future notifications,
while security-sensitive notifications always still deliver regardless of preference.

**Why this priority**: Lowest priority — the feature is fully functional and safe without user-
configurable preferences (in-app + email-for-everything is a reasonable default); preferences are a
refinement for reducing notification noise, not a safety-critical capability.

**Independent Test**: Can be fully tested by a user disabling email for a non-security-sensitive
category, triggering that category's event, and confirming no email is sent (while the in-app
notification still is) — then confirming a security-sensitive event still emails regardless.

**Acceptance Scenarios**:

1. **Given** a user disables email delivery for a non-security-sensitive notification category,
   **When** an event in that category occurs, **Then** the in-app notification is still created, but
   no email is sent.
2. **Given** any security-sensitive event category (password reset, email verification), **When** it
   occurs, **Then** an email is ALWAYS sent regardless of the user's preference setting — security-
   sensitive delivery cannot be opted out of (backlog acceptance baseline "security-sensitive
   messages are delivered through configured channel," Constitution XI).
3. **Given** a user with no preferences explicitly set, **When** any event occurs, **Then** the
   system applies a safe default (email enabled for all categories) rather than an undefined state.

---

### Edge Cases

- What happens when the same event would notify a user through two different reasons simultaneously
  (e.g., they are both a Project member AND the specific approval-eligible approver)? The system
  MUST create exactly one notification per user per event, not duplicate notifications for
  overlapping relevance reasons.
- What happens to a notification's content if the underlying entity it references is later deleted/
  archived (e.g., an Idea referenced in a comment-mention notification)? The notification's own
  recorded content (a snapshot at creation time, not a live reference) remains readable — mirrors
  011/014/015's established denormalization-for-independence precedent applied here to notification
  content.
- What happens when a user's email address changes (via 002's account settings, if such a flow
  exists) mid-flight for an in-progress notification? Not a distinct scenario this feature needs to
  handle specially — email is always sent to the recipient's current address at send time, looked up
  fresh, not cached from an earlier point.
- What happens when SMTP is not configured at all (empty `SMTP_HOST` in `Settings`, a valid
  deployment state per 001's scaffold)? Email delivery attempts MUST fail cleanly (consistent with
  the existing adapter's `return False`-on-failure contract) without raising, and in-app
  notifications MUST continue to work fully independent of SMTP configuration state.
- What happens when a notification template is missing for a specific event type/language
  combination? The system MUST fall back to the default language's template (User Story 2 scenario
  2) rather than failing to send or sending a broken/empty email.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST create an in-app `Notification` record for a user when an event
  relevant to them occurs (invitation requiring action, approval-eligibility, comment mention, and
  similar collaboration events).
- **FR-002**: A `Notification` MUST default to unread, and the system MUST allow the recipient to
  view their notifications ordered by recency and transition them to read (User Story 1 scenarios
  1-3).
- **FR-003**: Notifications MUST only be created for users with a legitimate reason to know about
  the triggering event — never broadcast beyond that (User Story 1 scenario 4, Constitution IV
  applied to notification targeting).
- **FR-004**: For security-sensitive events (password reset, email verification) and collaboration/
  approval events, the system MUST additionally send an email via the extended `NotificationPort`/
  `SmtpNotificationAdapter` (001, extended not replaced).
- **FR-005**: Email content MUST use a template localized to the recipient's language preference
  (005's pt-BR/en-US), falling back to a defined default when no preference is set (User Story 2
  scenarios 1-2, Edge Cases).
- **FR-006**: No email template MAY include long-lived secret values (passwords, API keys, stored
  credentials) in its payload (User Story 2 scenario 3, backlog acceptance baseline). A password-
  reset or email-verification link's single-use, short-lived token embedded in the link URL is
  explicitly NOT a violation of this requirement — such a token is the mechanism 002's existing
  reset/verification flow already relies on and is out of scope for this feature to redesign; this
  requirement instead prohibits things like echoing a user's current/old password, an API/provider
  credential (010), or any other durable secret unrelated to the single-use action the email exists
  to enable.
- **FR-007**: An in-app `Notification`'s creation and visibility MUST NOT be conditional on email
  delivery succeeding — the two are independent outcomes (User Story 3 scenario 1, backlog
  acceptance baseline).
- **FR-008**: The system MUST record an email delivery's success/failure status distinctly from the
  notification's own read/unread state (User Story 3 scenario 2).
- **FR-009**: A recorded email delivery failure MUST be inspectable (for troubleshooting/
  auditability) without exposing SMTP credentials or secret values (User Story 3 scenario 3,
  Constitution XII).
- **FR-010**: The system MUST allow a user to configure a baseline preference for whether
  non-security-sensitive notification categories also trigger email (User Story 4 scenario 1).
- **FR-011**: Security-sensitive notification categories MUST always deliver via email regardless of
  user preference — this cannot be disabled (User Story 4 scenario 2, backlog acceptance baseline,
  Constitution XI).
- **FR-012**: A user with no explicit preferences set MUST receive the safe default (email enabled
  for all categories), never an undefined or silently-disabled state (User Story 4 scenario 3).
- **FR-013**: Exactly one notification MUST be created per user per triggering event, even when
  multiple relevance reasons overlap for the same user (Edge Cases).
- **FR-014**: A notification's recorded content MUST be a snapshot independent of the referenced
  entity's later lifecycle changes (deletion/archival) — it remains readable regardless (Edge
  Cases).
- **FR-015**: Email delivery MUST fail cleanly (no exception propagation) when SMTP is unconfigured
  or unreachable, consistent with the existing `NotificationPort` contract's `return False`-on-
  failure guarantee (Edge Cases).
- **FR-016**: A missing template for a specific event/language combination MUST fall back to the
  default language's template, never fail to send or send broken content (Edge Cases).
- **FR-017**: The system MUST NOT reveal a user's notifications to any other user, consistent with
  the non-enumeration/access discipline established in 002-016.

### Key Entities

- **Notification**: Belongs to exactly one recipient User. Has event type, denormalized content
  snapshot (FR-014), read/unread state, created timestamp.
- **NotificationDelivery**: References a `Notification`. Has channel (`email` in this feature's
  scope; `push` reserved for 020), status (`sent`/`failed`/`skipped_by_preference`), attempted
  timestamp. Distinct from `Notification`'s own read state (FR-008).
- **NotificationPreference**: Belongs to exactly one User. Has per-category email-enabled flags,
  with security-sensitive categories not represented here at all (since they cannot be disabled,
  FR-011 — there is no flag to turn off, consistent with 010's fail-closed-by-construction
  precedent of removing the unsafe option entirely rather than defaulting it safely).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of security-sensitive events (password reset, email verification) result in an
  email send attempt regardless of any preference setting, verified by a representative test suite
  (FR-011, SC mirrors backlog's core acceptance baseline).
- **SC-002**: Zero email templates contain long-lived secret values (passwords, API keys, stored
  credentials) in their rendered output, verified by a representative test suite scanning rendered
  content — excluding the single-use reset/verification token a link legitimately requires per
  FR-006's clarified scope.
- **SC-003**: 100% of in-app notifications are created successfully even when email delivery fails,
  verified by a representative test suite simulating SMTP failure (FR-007, SC mirrors backlog's core
  acceptance baseline).
- **SC-004**: Zero duplicate notifications are created for a single user from a single triggering
  event, verified by a representative test suite with overlapping-relevance fixtures (FR-013).
- **SC-005**: 100% of notification/preference read/write requests are scoped to the requesting
  user's own data, verified by a representative test suite (FR-017).

## Assumptions

- This feature extends 001's already-functional `NotificationPort`/`SmtpNotificationAdapter` (verified
  by reading the actual source — not an inert placeholder, unlike 005/008's scaffolds) rather than
  replacing it with an Apprise-based adapter — PRD §19's Apprise/FCM mention is specifically about
  the future mobile push architecture (020's scope), not the email channel this feature builds.
- "Security-sensitive" notification categories in this feature's scope are password reset and email
  verification (002's existing auth flows) — a plan-level enumeration consistent with 002's already-
  implemented account-security surface, not a new product decision.
- This feature builds on 003/004/013's patterns as provisional dependencies (all prepared this
  session pending human review) — if human review of any materially changes invitation/approval
  event shapes, this feature requires revalidation. 002 is a final (already-implemented) dependency.
- In-app notification delivery in this feature is poll/request-driven (a standard GET inbox
  endpoint), not real-time WebSocket/SSE push — `ARCHITECTURE.md`'s note that "start with WebSocket/
  SSE only where UX needs it (board updates, notifications, run progress)" flags notifications as a
  candidate for realtime delivery, but this feature's own acceptance scenarios do not require it;
  realtime delivery, if added, is an enhancement layered on top of this feature's data model, not a
  requirement this feature itself must satisfy.
- 012 (agents-skills-runs) is explicitly NOT a dependency of this feature (per
  `FEATURE-DEPENDENCIES.yaml`) — notification-worthy events in this feature's scope come from
  003/004/013 (tenancy, RBAC, approvals), not from agent-run activity; a future feature could extend
  notifications to cover agent-run events without this feature needing to anticipate that now.
