# Feature Specification: User Account Lifecycle

**Feature Branch**: `025-user-lifecycle`

**Created**: 2026-08-16

**Status**: Draft

**Input**: User description: "Especificar ciclo de vida de conta de usuário no Agenith — inativação, reativação e exclusão de conta, com proteção do último OWNER de Organization (bloquear ação que deixaria a organização sem nenhum OWNER ativo), transferência de propriedade (ownership transfer) antes de permitir saída/inativação do último OWNER, encerramento de sessões ativas na inativação/exclusão, retenção e anonimização de dados pessoais, trilha de auditoria de todas essas ações, e regras de quem pode executar cada ação (ADMIN/OWNER de Organization vs. o próprio usuário sobre a própria conta). Baseado no gap 6 do audit api-frontend-parity.md: 'Account inactivation/deletion only after a dedicated specification defines last-OWNER protection, ownership transfer, retention/cascade, audit and reactivation. It must not be simulated by project membership revocation.'"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Self-service account deactivation (Priority: P1)

A user who no longer wants to use Agenith deactivates their own account from their account settings. Deactivation immediately signs them out everywhere and blocks new sign-ins, without deleting their historical contributions (tasks, comments, approvals they decided, audit trail).

**Why this priority**: This is the most common and lowest-risk lifecycle action and the direct product gap called out in the parity audit — today the only way to remove a user's access is to revoke them from individual projects one at a time, which is not account deactivation and leaves the account able to log back in.

**Independent Test**: A user with no Organization-OWNER responsibility deactivates their own account, is signed out, and a subsequent login attempt is rejected with a clear "account deactivated" state — deliverable and testable without building reactivation or deletion.

**Acceptance Scenarios**:

1. **Given** a logged-in user who is not the sole OWNER of any Organization, **When** they confirm self-deactivation from account settings, **Then** all of their active sessions are terminated, their account state becomes `inactive`, and an audit record is created with actor = the user themselves.
2. **Given** a deactivated account, **When** anyone attempts to log in with its credentials, **Then** authentication is rejected with a distinct "account deactivated" error (not a generic invalid-credentials error), and no session is issued.
3. **Given** a deactivated account, **When** other users view content the deactivated user previously created (tasks, comments, approval decisions), **Then** that content remains visible and attributed, unaffected by the deactivation.
4. **Given** a user who is the sole active OWNER of at least one Organization, **When** they attempt to deactivate their own account, **Then** the action is blocked with an explanation naming the affected Organization(s) and directing them to transfer ownership first.

---

### User Story 2 - Ownership transfer unblocks lifecycle actions (Priority: P1)

Before a sole Organization OWNER can deactivate or be removed, they (or another OWNER, if one exists) transfer the OWNER role to another existing Organization member, guaranteeing the Organization always keeps at least one active OWNER.

**Why this priority**: This is the safety mechanism the other two stories depend on; without it, deactivation/deletion cannot be safely enabled for OWNERs at all, which is most of the audit's "last-OWNER protection" gap.

**Independent Test**: Can be tested independently by performing a transfer between two existing Organization members and confirming role and capability changes, regardless of whether deactivation is exercised in the same test.

**Acceptance Scenarios**:

1. **Given** an Organization with exactly one active OWNER, **When** that OWNER transfers ownership to another existing member of the Organization, **Then** the target member's role becomes OWNER, the original OWNER's role becomes ADMIN, and an audit record captures both role changes as one traceable action.
2. **Given** an Organization with exactly one active OWNER, **When** that OWNER attempts to transfer ownership to a user who is not a member of the Organization, **Then** the action is rejected and no roles change.
3. **Given** an Organization with two or more active OWNERs, **When** one of them is deactivated or removed, **Then** the action succeeds without requiring a transfer, because at least one active OWNER remains.
4. **Given** a pending ownership transfer target who does not want the role, **When** [no explicit acceptance step exists per Assumptions], **Then** the transfer is immediate and does not require target confirmation — see Assumptions.

---

### User Story 3 - Reactivation restores a deactivated account (Priority: P2)

A user who previously deactivated their own account changes their mind and reactivates it, or an Organization ADMIN/OWNER reactivates an account they had deactivated, restoring the same role/membership state the account had before deactivation.

**Why this priority**: Reactivation is explicitly named in the audit gap and is required for deactivation to be a safe, reversible action rather than a disguised deletion; it is P2 because deactivation itself (Story 1) delivers value even before reactivation exists, whereas reactivation without deactivation has no meaning.

**Independent Test**: Deactivate an account, reactivate it, and confirm the account can log in again and its prior memberships/roles are unchanged — testable as a follow-up to Story 1 without touching deletion.

**Acceptance Scenarios**:

1. **Given** a self-deactivated account, **When** the owner of that account requests reactivation through the credential recovery/login flow, **Then** the account state returns to `active`, memberships/roles are unchanged from before deactivation, and an audit record is created.
2. **Given** an account deactivated by an Organization ADMIN/OWNER (administrative deactivation), **When** an Organization ADMIN/OWNER of at least one Organization the user belongs to reactivates it, **Then** the account state returns to `active` and an audit record captures the actor.
3. **Given** an account that was deleted (not merely deactivated), **When** anyone attempts to reactivate it, **Then** the action is rejected — deletion is not reversible through this flow (see Story 4 / Assumptions).

---

### User Story 4 - Permanent account deletion with retention and anonymization (Priority: P2)

A user requests permanent deletion of their own account (or an Organization OWNER/ADMIN removes a former user's account under organizational policy), and the system anonymizes the user's personal data while preserving the integrity of shared records (tasks, approvals, audit trail) that reference them.

**Why this priority**: Deletion is the highest-risk, least-frequently-used action of the four; it depends on deactivation, reactivation, and last-OWNER protection already existing, and the audit explicitly warns it must not be improvised without this dedicated spec.

**Independent Test**: Delete a deactivated test account and confirm personal identifiers (name, email, avatar) are irreversibly anonymized while historical records referencing the account remain internally consistent (no broken foreign keys, no orphaned approval decisions) — testable independently once Stories 1-2 exist.

**Acceptance Scenarios**:

1. **Given** a user account, **When** the account owner confirms permanent deletion (typed confirmation of a distinct phrase, per Assumptions), **Then** the account's personal data (name, email, avatar, password hash, active sessions) is irreversibly anonymized/removed, the account state becomes `deleted`, login becomes permanently impossible, and an audit record is created before anonymization occurs (audit captures the actor and timestamp, not the now-anonymized personal data).
2. **Given** a user who is the sole active OWNER of at least one Organization, **When** they attempt to delete their account, **Then** the action is blocked with the same ownership-transfer guidance as Story 1.
3. **Given** a deleted account that authored tasks, comments, or approval decisions, **When** other users view that historical content, **Then** the content remains visible with a stable, anonymized display label (e.g., "Deleted user") instead of the original name, and the underlying record IDs remain intact.
4. **Given** a deleted account, **When** anyone attempts to register a new account with the same email address, **Then** [see Assumptions — reasonable default: registration is allowed, since the email is no longer attached to recoverable personal data].
5. **Given** an Organization ADMIN/OWNER without the target user's own confirmation, **When** they attempt to permanently delete another user's account, **Then** [see Clarification Q1].

---

### Edge Cases

- What happens when a user is the sole active OWNER of **multiple** Organizations and only transfers ownership in one before attempting deactivation? → The action remains blocked; the block message enumerates every Organization still missing another active OWNER.
- What happens when two concurrent requests both try to transfer the last OWNER role away at the same time? → The system MUST enforce the last-active-OWNER invariant atomically at the data layer (not only at the API-validation layer), so a race cannot leave an Organization with zero active OWNERs.
- What happens to pending invitations proposed by a user who is then deactivated or deleted? → Pending invitations remain valid (the invitation is a Project-level record independent of the proposer's current account state); the proposer attribution is preserved (anonymized if the proposer was deleted).
- What happens to approval requests awaiting a decision from a user who is deactivated? → The request follows the existing Approval Engine escalation path (Workspace → Organization) as if the approver were simply unavailable; deactivation does not require new escalation logic.
- What happens when a deactivated user is the only remaining member (not necessarily OWNER) of a Workspace or Project with no Organization-level OWNER able to act? → Out of scope for this feature; membership administration for non-Organization-OWNER cases already exists (feature 004) and is unaffected by lifecycle state.
- What happens if a user attempts to reactivate their own account but the account was administratively deactivated by an ADMIN/OWNER for policy reasons? → Self-service reactivation is blocked for administrative deactivations; only an Organization ADMIN/OWNER of a shared Organization can reactivate (Story 3, Scenario 2). This distinction requires the system to track *who* deactivated the account, not just *that* it is inactive.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST support three account lifecycle states — `active`, `inactive`, `deleted` — as an explicit, auditable property of the user account, distinct from and unaffected by Project/Workspace membership revocation.
- **FR-002**: The system MUST allow a user to deactivate their own account, terminating all of that user's active sessions immediately and rejecting future login attempts with a distinct "account deactivated" response.
- **FR-003**: The system MUST allow an Organization ADMIN or OWNER to administratively deactivate the account of a user who is a member of that Organization (or any of its Workspaces/Projects), for policy/offboarding purposes.
- **FR-004**: The system MUST block any deactivation or deletion action (self-service or administrative) that would leave any Organization with zero active OWNERs, and MUST identify the blocking Organization(s) in the rejection.
- **FR-005**: The system MUST provide an ownership transfer action that reassigns the OWNER role from the current sole OWNER to another existing member of the same Organization in a single atomic operation, demoting the original OWNER to ADMIN.
- **FR-006**: The system MUST record an audit event for every deactivation, reactivation, ownership transfer, and deletion, capturing actor, target account, timestamp, and (for transfers) both role changes.
- **FR-007**: The system MUST allow reactivation of a self-deactivated account by its own owner, and MUST allow reactivation of an administratively-deactivated account only by an Organization ADMIN/OWNER sharing an Organization with the account.
- **FR-008**: The system MUST track which actor performed a deactivation (self vs. administrative) so reactivation eligibility (FR-007) can be enforced.
- **FR-009**: The system MUST NOT allow reactivation of an account in the `deleted` state.
- **FR-010**: The system MUST allow a user to permanently delete their own account subject to the same last-active-OWNER protection as deactivation (FR-004), requiring an explicit, distinct confirmation step separate from deactivation's confirmation.
- **FR-011**: Upon deletion, the system MUST irreversibly anonymize the account's personal data (name, email, avatar, password hash) while preserving referential integrity of records the account authored or decided (tasks, comments, approvals, audit entries), which continue to display a stable anonymized label.
- **FR-012**: The system MUST preserve the audit trail entry for the deletion action itself with the actor and timestamp, created before personal data anonymization occurs, so the deletion event remains provable after the account's personal data is gone.
- **FR-013**: All lifecycle actions (deactivate, reactivate, transfer ownership, delete) MUST enforce the same server-side RBAC boundaries as existing Organization role management — no lifecycle action may be performed through a weaker authorization path than the existing role-assignment endpoints.
- **FR-014**: Pending invitations, approval requests, and other records referencing a deactivated or deleted user MUST continue to function under existing feature behavior (invitation validity, approval escalation) without requiring the referenced user to be active.

### Key Entities

- **User Account Lifecycle State**: An explicit state (`active`, `inactive`, `deleted`) attached to the user identity, with a record of which actor most recently changed it and whether the deactivation was self-service or administrative — determines login eligibility and reactivation eligibility.
- **Ownership Transfer**: A single auditable action pairing two role changes within one Organization (new OWNER assignment + prior OWNER's demotion to ADMIN), used to satisfy the last-active-OWNER invariant before a sole OWNER can be deactivated or deleted.
- **Lifecycle Audit Entry**: An audit record (extending the existing authorization audit trail) capturing actor, target account, action type (deactivate/reactivate/transfer/delete), and timestamp for every lifecycle action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can deactivate their own account and be fully signed out across all sessions in under 5 seconds of confirming the action.
- **SC-002**: 100% of deactivation, reactivation, transfer, and deletion actions produce a corresponding audit entry — verified by comparing lifecycle action counts against audit entry counts in testing.
- **SC-003**: 0% of test scenarios can leave any Organization with zero active OWNERs, including under concurrent/racing requests.
- **SC-004**: After account deletion, none of the account's original personal identifiers (name, email, avatar) are retrievable through any product surface, while 100% of that account's historical tasks/comments/approvals remain intact and viewable.
- **SC-005**: Administrators can identify, in the Organization member list, which members are deactivated versus active, without needing to inspect audit logs.

## Assumptions

- **Ownership transfer requires no target acceptance step**: the current OWNER (or an existing ADMIN/OWNER acting administratively) can reassign the OWNER role to any existing Organization member unilaterally, consistent with how Organization role assignment already works today (feature 004) — no separate invitation/acceptance flow is introduced for the OWNER role itself.
- **Reactivation entry point**: self-service reactivation is initiated through the same login/password-recovery surface used today for other credential flows, since a deactivated user cannot reach authenticated account settings; administrative reactivation happens from the Organization member management surface.
- **Deletion confirmation mechanism**: permanent deletion requires the user to type a distinct confirmation phrase (not just a click-through dialog), consistent with the irreversible, destructive nature of the action and the project's general principle of confirming irreversible actions.
- **Re-registration after deletion**: registering a new account with the same email address previously used by a deleted account is allowed, since deletion anonymizes the email and it is no longer treated as in-use personal data of the original account.
- **Scope boundary — Workspace/Project-only membership**: this feature governs the Organization-level "last active OWNER" invariant only, because Organization is the top of the tenancy hierarchy (Organization > Workspace > Project) and Workspace/Project role administration already exists independently (feature 004) and is not blocked by user lifecycle state changes.
- **Data retention window**: no time-delayed/soft-delete grace period is introduced; deletion's anonymization is immediate and irreversible once confirmed, since a reversible "pending deletion" state is not required by the audit gap this feature addresses and would add scope not requested.

## Clarifications

### Q1: Administrative account deletion

**Context**: User Story 4 covers self-service deletion. Administrative deactivation (Story 1/FR-003) already has a clear precedent in existing Organization role management. Administrative *deletion* of another user's account is a materially more destructive, harder-to-reverse action.

**What we need to know**: Should an Organization ADMIN/OWNER be able to permanently delete another member's account at all, or is deletion exclusively self-service (with administrative offboarding limited to deactivation + Project/Workspace revocation, as already exists)?

**Decision**: Deletion is exclusively self-service. Organization ADMIN/OWNER administrative action is limited to deactivation (FR-003) and existing membership revocation (feature 004); it MUST NOT extend to permanently deleting another user's account. This keeps the most destructive, irreversible action under the sole control of the account's own owner, consistent with Constitution II (humans own project decisions) and XI (security by default) — administrators cannot unilaterally destroy another person's identity and authored history.
