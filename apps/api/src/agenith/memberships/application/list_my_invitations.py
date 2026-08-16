"""List invitations addressed to the caller, across all Projects (feature 027)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.domain.entities import ProjectInvitation
from agenith.memberships.infrastructure.repository import MembershipRepository


@dataclass
class MyInvitation:
    invitation: ProjectInvitation
    project_name: str


def list_my_invitations(db: DbSession, user_id: uuid.UUID) -> list[MyInvitation]:
    """Approved, unexpired invitations addressed to `user_id` (spec FR-001/FR-002)."""
    repo = MembershipRepository(db)
    now = datetime.now(UTC)
    rows = repo.list_pending_invitations_for_invitee(user_id, now)
    return [MyInvitation(invitation=invitation, project_name=name) for invitation, name in rows]
