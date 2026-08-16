"""Membership repository (CRUD for memberships, invitations, and audit events)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import and_, func
from sqlalchemy.orm import Session as DbSession

from agenith.memberships.domain.entities import (
    AuthorizationAuditEvent,
    AuthorizationAuditEventType,
    InvitationState,
    OrganizationMembership,
    OrganizationRole,
    ProjectInvitation,
    ProjectMembership,
    ProjectRole,
    WorkspaceMembership,
    WorkspaceRole,
)
from agenith.memberships.infrastructure.models import (
    AuthorizationAuditEventModel,
    OrganizationMembershipModel,
    ProjectInvitationModel,
    ProjectMembershipModel,
    WorkspaceMembershipModel,
)


class MembershipRepository:
    """Repository for Organization and Project membership persistence."""

    def __init__(self, db: DbSession):
        self.db = db

    # Organization Membership

    def create_organization_membership(
        self,
        id: uuid.UUID,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        role: OrganizationRole,
        created_at,
    ) -> OrganizationMembership:
        """Create and persist an OrganizationMembership."""
        model = OrganizationMembershipModel(
            id=id,
            organization_id=organization_id,
            user_id=user_id,
            role=role,
            created_at=created_at,
        )
        self.db.add(model)
        self.db.flush()
        return self._org_model_to_entity_required(model)

    def has_organization_membership(
        self, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> bool:
        """Check if a user has any membership in an Organization."""
        return (
            self.db.query(OrganizationMembershipModel)
            .filter(
                and_(
                    OrganizationMembershipModel.user_id == user_id,
                    OrganizationMembershipModel.organization_id == organization_id,
                )
            )
            .first()
            is not None
        )

    def get_organization_membership(
        self, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> OrganizationMembership | None:
        """Get an OrganizationMembership by user and organization IDs."""
        model = (
            self.db.query(OrganizationMembershipModel)
            .filter(
                and_(
                    OrganizationMembershipModel.user_id == user_id,
                    OrganizationMembershipModel.organization_id == organization_id,
                )
            )
            .first()
        )
        return self._org_model_to_entity_required(model) if model is not None else None

    def count_organization_owners(self, organization_id: uuid.UUID) -> int:
        """Count the number of OWNER-role members in an Organization (feature 004)."""
        return (
            self.db.query(func.count(OrganizationMembershipModel.id))
            .filter(
                and_(
                    OrganizationMembershipModel.organization_id == organization_id,
                    OrganizationMembershipModel.role == OrganizationRole.OWNER,
                )
            )
            .scalar() or 0
        )

    def count_active_owners_for_update(self, organization_id: uuid.UUID) -> int:
        """Row-lock every OWNER membership of `organization_id` and count how many belong to
        currently-active users (feature 025).

        MUST run inside the caller's transaction — the lock is held until commit/rollback,
        which is what makes the last-active-OWNER invariant safe under concurrent requests
        (research.md Decision 2): a second transaction racing to deactivate/transfer against
        the same Organization blocks on this query until the first commits, then re-reads
        fresh (Postgres READ COMMITTED gives each statement a new snapshot after a lock wait).
        """
        from agenith.identity.infrastructure.models import LifecycleStateEnum, UserModel

        owner_rows = (
            self.db.query(OrganizationMembershipModel)
            .filter(
                and_(
                    OrganizationMembershipModel.organization_id == organization_id,
                    OrganizationMembershipModel.role == OrganizationRole.OWNER,
                )
            )
            .with_for_update()
            .all()
        )
        if not owner_rows:
            return 0
        owner_user_ids = [row.user_id for row in owner_rows]
        return (
            self.db.query(func.count(UserModel.id))
            .filter(
                UserModel.id.in_(owner_user_ids),
                UserModel.lifecycle_state == LifecycleStateEnum.ACTIVE.value,
            )
            .scalar()
            or 0
        )

    def list_organizations_where_sole_active_owner(self, user_id: uuid.UUID) -> list[uuid.UUID]:
        """Organizations where `user_id` is currently the only active OWNER (feature 025).

        Locks each candidate Organization's OWNER rows via `count_active_owners_for_update`
        as part of the same guard — callers use this both to decide whether to block an
        action and to build the `organization_ids` list in the `409 last_active_owner`
        error body.
        """
        org_ids = [
            row.organization_id
            for row in self.db.query(OrganizationMembershipModel.organization_id)
            .filter(
                and_(
                    OrganizationMembershipModel.user_id == user_id,
                    OrganizationMembershipModel.role == OrganizationRole.OWNER,
                )
            )
            .all()
        ]
        blocking: list[uuid.UUID] = []
        for organization_id in org_ids:
            if self.count_active_owners_for_update(organization_id) <= 1:
                blocking.append(organization_id)
        return blocking

    def update_organization_membership_role(
        self,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        new_role: OrganizationRole,
    ) -> OrganizationMembership | None:
        """Update an OrganizationMembership's role (feature 004)."""
        model = (
            self.db.query(OrganizationMembershipModel)
            .filter(
                and_(
                    OrganizationMembershipModel.user_id == user_id,
                    OrganizationMembershipModel.organization_id == organization_id,
                )
            )
            .first()
        )
        if not model:
            return None
        model.role = new_role
        self.db.flush()
        return self._org_model_to_entity_required(model)

    # Project Membership

    def create_project_membership(
        self,
        id: uuid.UUID,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        role: ProjectRole,
        approver: bool = False,
        created_at=None,
    ) -> ProjectMembership:
        """Create and persist a ProjectMembership (feature 004 with role/approver)."""
        model = ProjectMembershipModel(
            id=id,
            project_id=project_id,
            user_id=user_id,
            role=role,
            approver=approver,
            created_at=created_at,
        )
        self.db.add(model)
        self.db.flush()
        return self._project_model_to_entity_required(model)

    def has_project_membership(self, user_id: uuid.UUID, project_id: uuid.UUID) -> bool:
        """Check if a user has a membership in a Project."""
        return (
            self.db.query(ProjectMembershipModel)
            .filter(
                and_(
                    ProjectMembershipModel.user_id == user_id,
                    ProjectMembershipModel.project_id == project_id,
                )
            )
            .first()
            is not None
        )

    def get_project_membership(
        self, user_id: uuid.UUID, project_id: uuid.UUID
    ) -> ProjectMembership | None:
        """Get a ProjectMembership by user and project IDs."""
        model = (
            self.db.query(ProjectMembershipModel)
            .filter(
                and_(
                    ProjectMembershipModel.user_id == user_id,
                    ProjectMembershipModel.project_id == project_id,
                )
            )
            .first()
        )
        return self._project_model_to_entity_required(model) if model is not None else None

    def count_project_managers(self, project_id: uuid.UUID) -> int:
        """Count PROJECT_MANAGER-role members in a Project (feature 004)."""
        return (
            self.db.query(func.count(ProjectMembershipModel.id))
            .filter(
                and_(
                    ProjectMembershipModel.project_id == project_id,
                    ProjectMembershipModel.role == ProjectRole.PROJECT_MANAGER,
                )
            )
            .scalar() or 0
        )

    def update_project_membership_role(
        self,
        user_id: uuid.UUID,
        project_id: uuid.UUID,
        new_role: ProjectRole,
    ) -> ProjectMembership | None:
        """Update a ProjectMembership's role (feature 004)."""
        model = (
            self.db.query(ProjectMembershipModel)
            .filter(
                and_(
                    ProjectMembershipModel.user_id == user_id,
                    ProjectMembershipModel.project_id == project_id,
                )
            )
            .first()
        )
        if not model:
            return None
        model.role = new_role
        self.db.flush()
        return self._project_model_to_entity_required(model)

    def update_project_membership_approver(
        self,
        user_id: uuid.UUID,
        project_id: uuid.UUID,
        approver: bool,
    ) -> ProjectMembership | None:
        """Update a ProjectMembership's approver flag (feature 004)."""
        model = (
            self.db.query(ProjectMembershipModel)
            .filter(
                and_(
                    ProjectMembershipModel.user_id == user_id,
                    ProjectMembershipModel.project_id == project_id,
                )
            )
            .first()
        )
        if not model:
            return None
        model.approver = approver
        self.db.flush()
        return self._project_model_to_entity_required(model)

    def delete_project_membership(
        self,
        user_id: uuid.UUID,
        project_id: uuid.UUID,
    ) -> bool:
        """Delete a ProjectMembership (feature 004 revoke)."""
        result = (
            self.db.query(ProjectMembershipModel)
            .filter(
                and_(
                    ProjectMembershipModel.user_id == user_id,
                    ProjectMembershipModel.project_id == project_id,
                )
            )
            .delete()
        )
        self.db.flush()
        return result > 0

    # Workspace Membership (feature 004)

    def create_workspace_membership(
        self,
        id: uuid.UUID,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        role: WorkspaceRole,
        created_at=None,
    ) -> WorkspaceMembership:
        """Create and persist a WorkspaceMembership (feature 004)."""
        model = WorkspaceMembershipModel(
            id=id,
            workspace_id=workspace_id,
            user_id=user_id,
            role=role,
            created_at=created_at,
        )
        self.db.add(model)
        self.db.flush()
        return self._workspace_model_to_entity_required(model)

    def get_workspace_membership(
        self, user_id: uuid.UUID, workspace_id: uuid.UUID
    ) -> WorkspaceMembership | None:
        """Get a WorkspaceMembership by user and workspace IDs (feature 004)."""
        model = (
            self.db.query(WorkspaceMembershipModel)
            .filter(
                and_(
                    WorkspaceMembershipModel.user_id == user_id,
                    WorkspaceMembershipModel.workspace_id == workspace_id,
                )
            )
            .first()
        )
        return self._workspace_model_to_entity_required(model) if model is not None else None

    def has_workspace_membership(
        self, user_id: uuid.UUID, workspace_id: uuid.UUID
    ) -> bool:
        """Check if a user has a membership in a Workspace (feature 004)."""
        return (
            self.db.query(WorkspaceMembershipModel)
            .filter(
                and_(
                    WorkspaceMembershipModel.user_id == user_id,
                    WorkspaceMembershipModel.workspace_id == workspace_id,
                )
            )
            .first()
            is not None
        )

    def update_workspace_membership_role(
        self,
        user_id: uuid.UUID,
        workspace_id: uuid.UUID,
        new_role: WorkspaceRole,
    ) -> WorkspaceMembership | None:
        """Update a WorkspaceMembership's role (feature 004)."""
        model = (
            self.db.query(WorkspaceMembershipModel)
            .filter(
                and_(
                    WorkspaceMembershipModel.user_id == user_id,
                    WorkspaceMembershipModel.workspace_id == workspace_id,
                )
            )
            .first()
        )
        if not model:
            return None
        model.role = new_role
        self.db.flush()
        return self._workspace_model_to_entity_required(model)

    # Project Invitations (feature 004)

    def create_project_invitation(
        self,
        id: uuid.UUID,
        project_id: uuid.UUID,
        invitee_user_id: uuid.UUID,
        inviter_user_id: uuid.UUID,
        suggested_role: ProjectRole,
        expires_at: datetime,
    ) -> ProjectInvitation:
        """Create and persist a ProjectInvitation (feature 004)."""
        model = ProjectInvitationModel(
            id=id,
            project_id=project_id,
            invitee_user_id=invitee_user_id,
            inviter_user_id=inviter_user_id,
            suggested_role=suggested_role,
            expires_at=expires_at,
        )
        self.db.add(model)
        self.db.flush()
        return self._invitation_model_to_entity_required(model)

    def get_project_invitation_by_id(
        self, invitation_id: uuid.UUID
    ) -> ProjectInvitation | None:
        """Get a ProjectInvitation by ID (feature 004)."""
        model = self.db.query(ProjectInvitationModel).filter_by(id=invitation_id).first()
        return self._invitation_model_to_entity_required(model) if model else None

    def get_pending_invitation(
        self, project_id: uuid.UUID, invitee_user_id: uuid.UUID
    ) -> ProjectInvitation | None:
        """Get the pending invitation for a user/Project pair, if any (feature 004)."""
        model = (
            self.db.query(ProjectInvitationModel)
            .filter(
                and_(
                    ProjectInvitationModel.project_id == project_id,
                    ProjectInvitationModel.invitee_user_id == invitee_user_id,
                    ProjectInvitationModel.state == InvitationState.PENDING,
                )
            )
            .first()
        )
        return self._invitation_model_to_entity_required(model) if model else None

    def list_pending_invitations_for_invitee(
        self, invitee_user_id: uuid.UUID, now: datetime
    ) -> list[tuple[ProjectInvitation, str]]:
        """List every approved, unexpired ProjectInvitation addressed to `invitee_user_id`,
        across all Projects, paired with the Project's name (feature 027 — the invitee has no
        membership yet, so they cannot otherwise resolve a name from project_id alone)."""
        from agenith.projects.infrastructure.models import ProjectModel

        rows = (
            self.db.query(ProjectInvitationModel, ProjectModel.name)
            .join(ProjectModel, ProjectModel.id == ProjectInvitationModel.project_id)
            .filter(
                and_(
                    ProjectInvitationModel.invitee_user_id == invitee_user_id,
                    ProjectInvitationModel.state == InvitationState.APPROVED,
                    ProjectInvitationModel.expires_at > now,
                )
            )
            .all()
        )
        return [
            (self._invitation_model_to_entity_required(model), name) for model, name in rows
        ]

    def list_invitations_for_project(
        self, project_id: uuid.UUID
    ) -> list[ProjectInvitation]:
        """List all ProjectInvitations for a Project (feature 004)."""
        models = (
            self.db.query(ProjectInvitationModel)
            .filter(ProjectInvitationModel.project_id == project_id)
            .all()
        )
        return [self._invitation_model_to_entity_required(model) for model in models]

    def update_invitation_state(
        self,
        invitation_id: uuid.UUID,
        new_state: InvitationState,
        decided_by_user_id: uuid.UUID | None = None,
        decided_at: datetime | None = None,
        accepted_at: datetime | None = None,
        canceled_by_user_id: uuid.UUID | None = None,
    ) -> ProjectInvitation | None:
        """Update a ProjectInvitation's state and related fields (feature 004)."""
        model = self.db.query(ProjectInvitationModel).filter_by(id=invitation_id).first()
        if not model:
            return None
        model.state = new_state
        if decided_by_user_id is not None:
            model.decided_by_user_id = decided_by_user_id
        if decided_at is not None:
            model.decided_at = decided_at
        if accepted_at is not None:
            model.accepted_at = accepted_at
        if canceled_by_user_id is not None:
            model.canceled_by_user_id = canceled_by_user_id
        self.db.flush()
        return self._invitation_model_to_entity_required(model)

    # Authorization Audit Events (feature 004)

    def record_audit_event(
        self,
        id: uuid.UUID,
        event_type: AuthorizationAuditEventType,
        actor_user_id: uuid.UUID,
        subject_user_id: uuid.UUID | None = None,
        organization_id: uuid.UUID | None = None,
        workspace_id: uuid.UUID | None = None,
        project_id: uuid.UUID | None = None,
        event_metadata: dict | None = None,
    ) -> AuthorizationAuditEvent:
        """Record an AuthorizationAuditEvent (feature 004)."""
        model = AuthorizationAuditEventModel(
            id=id,
            event_type=event_type,
            actor_user_id=actor_user_id,
            subject_user_id=subject_user_id,
            organization_id=organization_id,
            workspace_id=workspace_id,
            project_id=project_id,
            event_metadata=event_metadata,
        )
        self.db.add(model)
        self.db.flush()
        return self._audit_event_model_to_entity_required(model)

    def list_audit_events_for_organization(
        self, organization_id: uuid.UUID, limit: int = 100
    ) -> list[AuthorizationAuditEvent]:
        """List AuthorizationAuditEvents for an Organization (feature 004)."""
        models = (
            self.db.query(AuthorizationAuditEventModel)
            .filter(AuthorizationAuditEventModel.organization_id == organization_id)
            .order_by(AuthorizationAuditEventModel.created_at.desc())
            .limit(limit)
            .all()
        )
        return [self._audit_event_model_to_entity_required(model) for model in models]

    # Bulk membership listing (feature 013, read-only, additive — approver-eligibility resolution)

    def list_project_members(self, project_id: uuid.UUID) -> list[ProjectMembership]:
        """List all ProjectMemberships for a Project (feature 013's eligible-approver resolution)."""
        models = (
            self.db.query(ProjectMembershipModel)
            .filter(ProjectMembershipModel.project_id == project_id)
            .all()
        )
        return [self._project_model_to_entity_required(model) for model in models]

    def list_workspace_members(self, workspace_id: uuid.UUID) -> list[WorkspaceMembership]:
        """List all WorkspaceMemberships for a Workspace (feature 013's escalation tier)."""
        models = (
            self.db.query(WorkspaceMembershipModel)
            .filter(WorkspaceMembershipModel.workspace_id == workspace_id)
            .all()
        )
        return [self._workspace_model_to_entity_required(model) for model in models]

    def list_organization_members(self, organization_id: uuid.UUID) -> list[OrganizationMembership]:
        """List all OrganizationMemberships for an Organization (feature 013's escalation tier)."""
        models = (
            self.db.query(OrganizationMembershipModel)
            .filter(OrganizationMembershipModel.organization_id == organization_id)
            .all()
        )
        return [self._org_model_to_entity_required(model) for model in models]

    # Entity converters

    @staticmethod
    def _org_model_to_entity_required(
        model: OrganizationMembershipModel,
    ) -> OrganizationMembership:
        """Convert an OrganizationMembershipModel to a domain entity."""
        return OrganizationMembership(
            id=model.id,
            organization_id=model.organization_id,
            user_id=model.user_id,
            role=model.role,
            created_at=model.created_at,
        )

    @staticmethod
    def _project_model_to_entity_required(model: ProjectMembershipModel) -> ProjectMembership:
        """Convert a ProjectMembershipModel to a domain entity (feature 004 with role/approver)."""
        return ProjectMembership(
            id=model.id,
            project_id=model.project_id,
            user_id=model.user_id,
            role=model.role,
            approver=model.approver,
            created_at=model.created_at,
        )

    @staticmethod
    def _workspace_model_to_entity_required(
        model: WorkspaceMembershipModel,
    ) -> WorkspaceMembership:
        """Convert a WorkspaceMembershipModel to a domain entity (feature 004)."""
        return WorkspaceMembership(
            id=model.id,
            workspace_id=model.workspace_id,
            user_id=model.user_id,
            role=model.role,
            created_at=model.created_at,
        )

    @staticmethod
    def _invitation_model_to_entity_required(
        model: ProjectInvitationModel,
    ) -> ProjectInvitation:
        """Convert a ProjectInvitationModel to a domain entity (feature 004)."""
        return ProjectInvitation(
            id=model.id,
            project_id=model.project_id,
            invitee_user_id=model.invitee_user_id,
            inviter_user_id=model.inviter_user_id,
            suggested_role=model.suggested_role,
            state=model.state,
            proposed_at=model.proposed_at,
            decided_by_user_id=model.decided_by_user_id,
            decided_at=model.decided_at,
            accepted_at=model.accepted_at,
            expires_at=model.expires_at,
            canceled_by_user_id=model.canceled_by_user_id,
        )

    @staticmethod
    def _audit_event_model_to_entity_required(
        model: AuthorizationAuditEventModel,
    ) -> AuthorizationAuditEvent:
        """Convert an AuthorizationAuditEventModel to a domain entity (feature 004)."""
        return AuthorizationAuditEvent(
            id=model.id,
            event_type=model.event_type,
            actor_user_id=model.actor_user_id,
            subject_user_id=model.subject_user_id,
            organization_id=model.organization_id,
            workspace_id=model.workspace_id,
            project_id=model.project_id,
            event_metadata=model.event_metadata,
            created_at=model.created_at,
        )
