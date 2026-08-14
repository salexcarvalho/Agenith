# Feature Specification: Identity & Authentication

**Feature Branch**: `002-identity-authentication`

**Created**: 2026-08-13

**Status**: Draft

**Input**: User description: "Identity account, secure authentication, email verification, password reset, session management and account security foundations for Agenith. Sources: PRD §6 (Authentication and account) and §27 (Security baseline), Constitution XI (Security by default) and V (API-first architecture), docs/architecture/SECURITY.md (Identity controls), specs/backlog/002-identity-authentication.md. In scope: registration/login, email verification via SMTP adapter, forgot/reset password with expiring single-use token, refresh/session lifecycle and logout, session/device listing and revoke, rate-limiting and audit of security-relevant auth events. Out of scope: SSO/SAML, GitHub login, enterprise identity federation, full org/workspace/project RBAC (003/004), any product feature (ideas/boards/tasks)."

## Clarifications

### Session 2026-08-13

- Q: Quanto tempo uma sessão de login pode ficar inativa antes de expirar automaticamente e exigir novo login? → A: 24 horas de inatividade.
- Q: Depois de quanto tempo um link/token de reset de senha ou verificação de email deve expirar? → A: 1 hora para ambos (reset e verificação).
- Q: Qual regra mínima de força de senha o Agenith deve exigir no registro/reset? → A: mínimo 8 caracteres, exigindo maiúscula, minúscula, número e símbolo.
- Q: Quantas tentativas de login falhas devem ser permitidas antes do sistema aplicar um bloqueio temporário? → A: 5 tentativas falhas em 15 minutos → bloqueio de 15 minutos.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and verify an account (Priority: P1)

A new user signs up with an email address and password, then verifies their email address before the account becomes fully usable.

**Why this priority**: No other authentication flow (login, reset, session management) has meaning without an account that exists and is confirmed to belong to a real, reachable email address.

**Independent Test**: Can be fully tested by submitting a registration request with a valid email/password, receiving a verification message, following the verification link/code, and confirming the account transitions from unverified to verified.

**Acceptance Scenarios**:

1. **Given** no existing account for an email address, **When** a person submits registration with that email and a password meeting the password policy, **Then** an account is created in an unverified state and a verification message is sent to that email address.
2. **Given** an unverified account and a valid, unexpired verification token, **When** the person submits that token, **Then** the account transitions to verified and can proceed to log in.
3. **Given** an unverified account, **When** the person attempts to log in, **Then** the system denies full access and indicates that email verification is required.
4. **Given** an email address that already has an account, **When** a person submits registration with that same email, **Then** the system does not create a duplicate account and does not reveal whether the email is already registered beyond a generic, non-account-enumerating response.
5. **Given** a password that does not meet the password policy, **When** a person submits registration, **Then** the system rejects the request and explains which policy requirement was not met.

---

### User Story 2 - Log in, stay signed in, and log out (Priority: P1)

A verified user logs in with their email and password, remains signed in across requests via a session, and can explicitly log out — from the current device or from all devices.

**Why this priority**: This is the core authentication loop every other Agenith feature depends on; without it, no protected functionality in any later feature can be accessed.

**Independent Test**: Can be fully tested by logging in with valid credentials, confirming subsequent authenticated requests succeed, then logging out and confirming the same session no longer grants access.

**Acceptance Scenarios**:

1. **Given** a verified account with correct credentials, **When** the person logs in, **Then** a session is established and the person can access authenticated functionality without re-entering credentials.
2. **Given** a verified account, **When** the person submits an incorrect password, **Then** the system denies login without revealing whether the email or the password was the incorrect part.
3. **Given** an active session, **When** the person logs out of the current session, **Then** that session is immediately invalidated and no longer grants access.
4. **Given** multiple active sessions across devices, **When** the person chooses "log out of all sessions," **Then** every session for that account is invalidated.
5. **Given** a session that has been idle beyond the session's maximum lifetime, **When** the person makes a request, **Then** the system denies the request and requires the person to log in again.

---

### User Story 3 - Recover a forgotten password (Priority: P2)

A user who forgot their password requests a reset, receives a single-use link/code by email, and sets a new password.

**Why this priority**: Second in priority to the core login loop — account recovery is essential for retention but is only reachable after registration/login exist.

**Independent Test**: Can be fully tested by requesting a reset for a known account, following the emailed reset token, submitting a new password, and confirming the old password no longer works while the new one does.

**Acceptance Scenarios**:

1. **Given** an account with a known email address, **When** the person requests a password reset, **Then** a single-use, time-limited reset token is generated and sent to that email address.
2. **Given** an email address with no matching account, **When** a password reset is requested for it, **Then** the system responds the same way as for a known account (no account-existence disclosure) and sends no email.
3. **Given** a valid, unexpired, unused reset token, **When** the person submits it with a new password meeting the password policy, **Then** the password is updated and the token becomes invalid for further use.
4. **Given** a reset token that has already been used once, **When** it is submitted again, **Then** the system rejects it as invalid.
5. **Given** a reset token past its expiration window, **When** it is submitted, **Then** the system rejects it as expired and the person must request a new one.
6. **Given** a successful password reset, **When** the reset completes, **Then** all of that account's existing sessions are invalidated, requiring fresh login everywhere.

---

### User Story 4 - Review and revoke active sessions (Priority: P3)

A logged-in user views a list of their active sessions/devices and can revoke any session other than (or including) the one currently in use.

**Why this priority**: Valuable security/account-control capability, but depends on sessions already existing (US2) and is lower urgency than the core login and recovery loops.

**Independent Test**: Can be fully tested by logging in from more than one context, viewing the session list, revoking one non-current session, and confirming only that session lost access while others remain valid.

**Acceptance Scenarios**:

1. **Given** an account with multiple active sessions, **When** the person requests their session list, **Then** each session shows enough identifying context (e.g., approximate creation time, last-used time, general device/client descriptor) to let the person recognize or distinguish it, without exposing another user's data.
2. **Given** a session list, **When** the person revokes a specific non-current session, **Then** that session is invalidated immediately and no longer grants access, while other sessions remain valid.
3. **Given** a session list, **When** the person revokes the session they are currently using, **Then** that session is invalidated and the person is effectively logged out of the current context.

---

### Edge Cases

- What happens when someone submits repeated failed login attempts for the same account in a short window? After 5 failed login attempts for the same account within 15 minutes, the system MUST temporarily block further login attempts for that account for 15 minutes, and MUST record the pattern as a security-relevant audit event. Rate-limiting in this feature is scoped per-account only; origin/IP-based rate-limiting is explicitly out of scope for 002 and may be addressed by a later feature if abuse patterns require it.
- What happens when a verification or reset email fails to send (SMTP adapter failure)? The request must not silently appear successful to the point of misleading the user about deliverability, while still not disclosing account existence for the reset flow specifically.
- What happens if a user requests a new verification email before the previous one expires? The system must invalidate the previous verification token when issuing a new one, so only the newest token is valid.
- What happens if an account's email is changed (if supported) while a verification/reset token for the old address is outstanding? Out of scope for this feature — email-change flow is not in the backlog brief for 002 and is not specified here.
- What happens when a password reset is completed for an account that had zero prior sessions? No sessions to invalidate; the reset still succeeds and the account can log in fresh.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow a person to register an account with an email address and a password meeting the password policy: minimum 8 characters, including at least one uppercase letter, one lowercase letter, one number, and one symbol.
- **FR-002**: The system MUST send an email verification message to the address used at registration, containing a single-use verification token that expires 1 hour after issuance.
- **FR-003**: The system MUST NOT grant full authenticated access to an account until its email address has been verified; unverified accounts attempting to log in MUST receive a response indicating verification is required.
- **FR-004**: The system MUST reject registration for an email address that already has an account without revealing to the requester whether that email is already registered.
- **FR-005**: The system MUST allow a verified account to log in with correct email/password credentials and MUST deny login with incorrect credentials without indicating which field (email or password) was incorrect.
- **FR-006**: The system MUST establish a session upon successful login that persists across subsequent requests until logout, explicit revocation, or expiration.
- **FR-007**: The system MUST allow a logged-in person to log out of their current session, immediately invalidating it.
- **FR-008**: The system MUST allow a logged-in person to log out of all of their sessions at once, immediately invalidating every one of them.
- **FR-009**: The system MUST expire a session after it has been idle for 24 hours (no authenticated request made within that window), requiring fresh login afterward.
- **FR-010**: The system MUST allow a person to request a password reset by submitting an email address, and MUST respond identically regardless of whether that email has a matching account.
- **FR-011**: The system MUST send a single-use password reset token, expiring 1 hour after issuance, by email only when the submitted email matches an existing account.
- **FR-012**: The system MUST allow a person holding a valid, unexpired, unused reset token to set a new password meeting the password policy; the token MUST become permanently invalid immediately after that use.
- **FR-013**: The system MUST reject an expired or already-used reset token as invalid, without revealing further detail about why.
- **FR-014**: The system MUST invalidate all of an account's existing sessions when that account's password is reset.
- **FR-015**: The system MUST allow a logged-in person to view a list of their own active sessions with enough distinguishing, non-sensitive context to recognize each one.
- **FR-016**: The system MUST allow a logged-in person to revoke any one of their own active sessions individually, including the session currently in use.
- **FR-017**: The system MUST never store or log a password or an active verification/reset token in a directly readable (plaintext/reversible) form.
- **FR-018**: The system MUST apply rate-limiting/brute-force protection to login (5 failed attempts per account within 15 minutes triggers a 15-minute temporary block on further attempts for that account), and MUST apply reasonable rate-limiting to registration and password-reset-request actions to prevent abuse. The system MUST record security-relevant authentication events (registration, login success/failure, logout, password reset, session revocation, rate-limit block triggered) as auditable events.
- **FR-019**: This feature MUST NOT implement SSO/SAML, GitHub-based login, enterprise identity federation, or any organization/workspace/project role-based authorization — those are handled by later features.
- **FR-020**: All user-facing text for registration, login, verification, password reset, and session management MUST be available in both `en-US` and `pt-BR`.

### Key Entities

- **User**: A person's account identity — email address, password credential (hashed, never plaintext), verification status, creation timestamp. Does not yet carry organization/workspace/project membership (that is introduced in 003).
- **EmailVerificationToken**: A single-use, time-limited token tied to one User, used to confirm control of the registration email address. Superseded tokens become invalid when a new one is issued for the same purpose.
- **PasswordResetToken**: A single-use, time-limited token tied to one User, used to authorize setting a new password without the old one. Becomes invalid immediately after use or upon expiration.
- **Session**: A logged-in context for one User, with creation time, last-used time, a non-sensitive device/client descriptor, and a distinct revoked/active state. Multiple sessions may exist concurrently per User.
- **AuthAuditEvent**: A record of a security-relevant authentication action (registration, login success/failure, logout, reset requested/completed, session revoked) with actor, timestamp, and outcome, retained for security review.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new user can go from submitting registration to having a verified, login-capable account in under 5 minutes of active effort (excluding time waiting for the user to check their email).
- **SC-002**: 100% of stored password and active token values are non-reversible/non-plaintext when inspected directly in the data store.
- **SC-003**: A user who forgets their password can regain access to their account without support intervention in a single self-service flow.
- **SC-004**: Every login failure, successful login, logout, password reset, and session revocation produces exactly one corresponding audit record, with zero gaps observed across a representative test run of all flows.
- **SC-005**: All registration, login, verification, password-reset, and session-management screens/messages render correctly in both `en-US` and `pt-BR`, with no hardcoded string left untranslated.
- **SC-006**: An account-enumeration attempt (probing whether an email is registered via registration or reset-request responses) cannot distinguish "email exists" from "email does not exist" based on the response alone.

## Assumptions

- "Account" in this feature means a standalone User identity only; Organization/Workspace/Project association is out of scope and is introduced starting in `003-organization-workspace-project` per the spec backlog.
- Password policy (minimum 8 characters, uppercase, lowercase, number, symbol — see FR-001) was set via human clarification during this feature's preparation; no other Agenith document defines it elsewhere.
- "Session" in this feature is an authentication session concept independent of any specific transport mechanism; the exact transport (e.g., cookie vs. bearer token) is a technical-plan decision, not a specification-level behavior, and does not change any acceptance scenario above.
- Device/client descriptor shown in session listing (FR-015) is derived from ordinary request metadata (e.g., user-agent), not a dedicated device-fingerprinting system.
- GitHub OAuth is explicitly deferred (per PRD §6: "GitHub OAuth can be implemented with the GitHub integration phase; it is not a prerequisite for the first authentication slice").
