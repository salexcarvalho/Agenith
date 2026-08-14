"""Assign organization role (feature 004, US1, T025)."""
import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType, OrganizationRole
from agenith.memberships.domain.errors import LastOwnerRequired
from agenith.memberships.infrastructure.repository import MembershipRepository


def assign_organization_role(
    db: DbSession,
    actor_user_id: uuid.UUID,
    target_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    new_role: OrganizationRole,
) -> None:
    """Assign or change an organization member's role.

    Args:
        db: Database session
        actor_user_id: User making the change (must be OWNER or ADMIN)
        target_user_id: User whose role is being changed
        organization_id: Organization ID
        new_role: New role to assign

    Raises:
        LastOwnerRequired: If trying to demote/remove the last OWNER
    """
    membership_repo = MembershipRepository(db)

    # Get current membership
    current = membership_repo.get_organization_membership(target_user_id, organization_id)
    if not current:
        raise ValueError("Target user is not a member of this organization")

    # Check last-owner guard: if changing FROM OWNER to non-OWNER
    if current.role == OrganizationRole.OWNER and new_role != OrganizationRole.OWNER:
        owner_count = membership_repo.count_organization_owners(organization_id)
        if owner_count <= 1:
            raise LastOwnerRequired(
                "Cannot remove or demote the last OWNER of an Organization"
            )

    # Update role
    membership_repo.update_organization_membership_role(
        user_id=target_user_id,
        organization_id=organization_id,
        new_role=new_role,
    )

    # Record audit event
    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.ROLE_ASSIGNED,
        actor_user_id=actor_user_id,
        subject_user_id=target_user_id,
        organization_id=organization_id,
        event_metadata={
            "level": "organization",
            "old_role": current.role.value,
            "new_role": new_role.value,
        },
    )
