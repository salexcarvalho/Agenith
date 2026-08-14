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
