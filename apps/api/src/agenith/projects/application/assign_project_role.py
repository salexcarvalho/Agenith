"""Assign project role directly (feature 004, US1, T026a)."""
import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType, ProjectRole
from agenith.memberships.domain.errors import NotFound
from agenith.memberships.infrastructure.repository import MembershipRepository


def assign_project_role(
    db: DbSession,
    actor_user_id: uuid.UUID,
    target_user_id: uuid.UUID,
    project_id: uuid.UUID,
    new_role: ProjectRole | None,
    approver: bool | None,
) -> None:
    """Directly update an existing Project member's role and/or approver flag.

    Never creates a new ProjectMembership (FR-002 boundary with the invitation
    flow, FR-005-013) — the target user must already be a Project member.

    Args:
        db: Database session
        actor_user_id: User making the change (must be PROJECT_MANAGER)
        target_user_id: User whose role/approver flag is being changed
        project_id: Project ID
        new_role: New role to assign, if provided
        approver: New approver flag, if provided

    Raises:
        NotFound: If target user has no existing ProjectMembership.
    """
    membership_repo = MembershipRepository(db)

    current = membership_repo.get_project_membership(target_user_id, project_id)
    if current is None:
        raise NotFound("Target user is not a member of this project")

    old_role_value = current.role.value
    old_approver = current.approver

    if new_role is not None:
        membership_repo.update_project_membership_role(
            user_id=target_user_id, project_id=project_id, new_role=new_role,
        )
    if approver is not None:
        membership_repo.update_project_membership_approver(
            user_id=target_user_id, project_id=project_id, approver=approver,
        )

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.ROLE_ASSIGNED,
        actor_user_id=actor_user_id,
        subject_user_id=target_user_id,
        project_id=project_id,
        event_metadata={
            "level": "project",
            "old_role": old_role_value,
            "new_role": new_role.value if new_role is not None else old_role_value,
            "old_approver": old_approver,
            "new_approver": approver if approver is not None else old_approver,
        },
    )
