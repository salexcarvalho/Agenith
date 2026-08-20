from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class OrganizationRole(str, Enum):
    """Organization roles.

    Feature 004 extends from bootstrap's OWNER-only to full RBAC.
    """

    OWNER = "OWNER"
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"


@dataclass(frozen=True)
class OrganizationMembership:
    """Organization membership (framework-free).

    Represents a user's membership in an organization with a role.
    """

    id: uuid.UUID
    organization_id: uuid.UUID
    user_id: uuid.UUID
    role: OrganizationRole
    created_at: datetime


class WorkspaceRole(str, Enum):
    """Workspace roles (feature 004)."""

    OWNER = "OWNER"
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"
    VIEWER = "VIEWER"


class ProjectRole(str, Enum):
    """Project roles (feature 004)."""

    PROJECT_MANAGER = "PROJECT_MANAGER"
    EDITOR = "EDITOR"
    MEMBER = "MEMBER"
    VIEWER = "VIEWER"
    # feature 037 (ADR-0015): external guest scoped to the brainstorm surface
    GUEST = "GUEST"


class InvitationState(str, Enum):
    """ProjectInvitation state machine (feature 004)."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ACCEPTED = "accepted"
    EXPIRED = "expired"
    CANCELED = "canceled"


class AuthorizationAuditEventType(str, Enum):
    """Authorization audit event types (feature 004)."""

    ROLE_ASSIGNED = "role_assigned"
    INVITATION_PROPOSED = "invitation_proposed"
    INVITATION_APPROVED = "invitation_approved"
    INVITATION_REJECTED = "invitation_rejected"
    INVITATION_ACCEPTED = "invitation_accepted"
    INVITATION_EXPIRED = "invitation_expired"
    INVITATION_CANCELED = "invitation_canceled"
    MEMBERSHIP_REVOKED = "membership_revoked"

    # AI provider/catalog audit events (feature 010, additive)
    AI_CREDENTIAL_CONFIGURED = "ai_credential_configured"
    AI_CREDENTIAL_ROTATED = "ai_credential_rotated"
    AI_CREDENTIAL_REMOVED = "ai_credential_removed"
    AI_MODEL_REGISTERED = "ai_model_registered"
    AI_MODEL_ENABLED = "ai_model_enabled"
    AI_MODEL_DISABLED = "ai_model_disabled"
    AI_WORKSPACE_OVERRIDE_PERMISSION_CHANGED = "ai_workspace_override_permission_changed"
    AI_WORKSPACE_OVERRIDE_SET = "ai_workspace_override_set"
    AI_WORKSPACE_OVERRIDE_REMOVED = "ai_workspace_override_removed"

    # Agent/Skill/Run audit events (feature 012, additive)
    AGENT_ENABLED = "agent_enabled"
    AGENT_DISABLED = "agent_disabled"
    AGENT_RUN_STARTED = "agent_run_started"

    # Approval Engine audit events (feature 013, additive)
    APPROVAL_POLICY_SET = "approval_policy_set"
    APPROVAL_REQUEST_CREATED = "approval_request_created"
    APPROVAL_SUPERVISED_ACTION_LOGGED = "approval_supervised_action_logged"
    APPROVAL_DECISION_RECORDED = "approval_decision_recorded"
    APPROVAL_REQUEST_CANCELLED = "approval_request_cancelled"

    # Project Memory audit events (feature 014, additive)
    MEMORY_GRANT_CREATED = "memory_grant_created"
    MEMORY_GRANT_REVOKED = "memory_grant_revoked"
    MEMORY_RETENTION_POLICY_SET = "memory_retention_policy_set"
    MEMORY_RECORD_DELETED = "memory_record_deleted"

    # SpecKit Product Integration audit events (feature 015, additive)
    SPECKIT_CONTEXT_ASSEMBLED = "speckit_context_assembled"
    SPECKIT_EXPORT_REQUESTED = "speckit_export_requested"
    SPECKIT_EXPORT_FINALIZED = "speckit_export_finalized"

    # GitHub Integration audit events (feature 016, additive)
    GITHUB_CONNECTION_CREATED = "github_connection_created"
    GITHUB_CONNECTION_REVOKED = "github_connection_revoked"
    GITHUB_REPOSITORY_LINKED = "github_repository_linked"
    GITHUB_ISSUE_CREATED = "github_issue_created"

    # User Account Lifecycle audit events (feature 025, additive)
    OWNERSHIP_TRANSFERRED = "ownership_transferred"

    # Project archive/restore audit events (feature 027, additive)
    PROJECT_ARCHIVED = "project_archived"
    PROJECT_RESTORED = "project_restored"


@dataclass(frozen=True)
class WorkspaceMembership:
    """Workspace membership (framework-free, feature 004)."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    user_id: uuid.UUID
    role: WorkspaceRole
    created_at: datetime


@dataclass(frozen=True)
class ProjectMembership:
    """Project membership (framework-free).

    Represents explicit project membership. Added role and approver flag in feature 004.
    """

    id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID
    role: ProjectRole
    approver: bool
    created_at: datetime


@dataclass(frozen=True)
class ProjectInvitation:
    """Project invitation (framework-free, feature 004)."""

    id: uuid.UUID
    project_id: uuid.UUID
    invitee_user_id: uuid.UUID
    inviter_user_id: uuid.UUID
    suggested_role: ProjectRole
    state: InvitationState
    proposed_at: datetime
    decided_by_user_id: uuid.UUID | None
    decided_at: datetime | None
    accepted_at: datetime | None
    expires_at: datetime
    canceled_by_user_id: uuid.UUID | None


@dataclass(frozen=True)
class AuthorizationAuditEvent:
    """Authorization audit event (framework-free, feature 004)."""

    id: uuid.UUID
    event_type: AuthorizationAuditEventType
    actor_user_id: uuid.UUID
    subject_user_id: uuid.UUID | None
    organization_id: uuid.UUID | None
    workspace_id: uuid.UUID | None
    project_id: uuid.UUID | None
    event_metadata: dict | None
    created_at: datetime
