"""Assign workspace role (feature 004, US1, T026)."""
import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType, WorkspaceRole
from agenith.memberships.infrastructure.repository import MembershipRepository


def assign_workspace_role(
    db: DbSession,
    actor_user_id: uuid.UUID,
    target_user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    new_role: WorkspaceRole,
) -> None:
    """Assign or change a workspace member's role.

    Creates the WorkspaceMembership if the target user has none yet for this
    Workspace (FR-002 — Workspace roles are Organization-owner/admin-assignable).

    Args:
        db: Database session
        actor_user_id: User making the change (must hold Organization role-assignment capability)
        target_user_id: User whose role is being changed
        workspace_id: Workspace ID
        new_role: New role to assign
    """
    membership_repo = MembershipRepository(db)

    current = membership_repo.get_workspace_membership(target_user_id, workspace_id)
    old_role_value = current.role.value if current else None

    if current is None:
        membership_repo.create_workspace_membership(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            user_id=target_user_id,
            role=new_role,
            created_at=None,
        )
    else:
        membership_repo.update_workspace_membership_role(
            user_id=target_user_id,
            workspace_id=workspace_id,
            new_role=new_role,
        )

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.ROLE_ASSIGNED,
        actor_user_id=actor_user_id,
        subject_user_id=target_user_id,
        workspace_id=workspace_id,
        event_metadata={
            "level": "workspace",
            "old_role": old_role_value,
            "new_role": new_role.value,
        },
    )
