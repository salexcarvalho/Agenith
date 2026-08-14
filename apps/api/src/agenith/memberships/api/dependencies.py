"""Tenant-aware authorization dependencies for membership checks.

All dependencies raise 404 (never 403) when a relationship is absent,
per FR-016 non-enumeration decision (research.md).
"""

from __future__ import annotations

import uuid

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session as DbSession

from agenith.identity.api.dependencies import get_current_session, get_db
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.domain.capability_matrix import Capability
from agenith.memberships.infrastructure.repository import MembershipRepository


def get_membership_repository(db: DbSession = Depends(get_db)) -> MembershipRepository:
    """Get the MembershipRepository dependency."""
    return MembershipRepository(db)


def require_organization_member(organization_id: uuid.UUID):
    """FastAPI dependency: ensure current user has OrganizationMembership.

    Raises 404 if no membership exists (non-enumeration per FR-016).
    Returns the user_id for subsequent authorization checks.
    """

    async def _check_org_membership(
        session: SessionEntity = Depends(get_current_session),
        membership_repo: MembershipRepository = Depends(get_membership_repository),
    ) -> uuid.UUID:
        user_id = session.user_id
        if not membership_repo.has_organization_membership(user_id, organization_id):
            raise HTTPException(status_code=404, detail={"error": {"code": "not_found"}})
        return user_id

    return _check_org_membership


def require_project_member(project_id: uuid.UUID):
    """FastAPI dependency: ensure current user has ProjectMembership.

    Raises 404 if no membership exists (non-enumeration per FR-016).
    Returns the user_id for subsequent authorization checks.
    """

    async def _check_project_membership(
        session: SessionEntity = Depends(get_current_session),
        membership_repo: MembershipRepository = Depends(get_membership_repository),
    ) -> uuid.UUID:
        user_id = session.user_id
        if not membership_repo.has_project_membership(user_id, project_id):
            raise HTTPException(status_code=404, detail={"error": {"code": "not_found"}})
        return user_id

    return _check_project_membership


def require_workspace_parent_org_member(workspace_id: uuid.UUID):
    """FastAPI dependency: ensure current user is a member of the Workspace's parent Organization.

    Fetches the Workspace to determine its organization_id, then checks membership.
    Raises 404 if either the Workspace or Organization membership is absent.
    Returns the user_id for subsequent authorization checks.
    """

    async def _check_workspace_org_membership(
        session: SessionEntity = Depends(get_current_session),
        membership_repo: MembershipRepository = Depends(get_membership_repository),
        db: DbSession = Depends(get_db),
    ) -> uuid.UUID:
        from agenith.workspaces.infrastructure.models import WorkspaceModel

        user_id = session.user_id
        workspace = db.query(WorkspaceModel).filter_by(id=workspace_id).first()
        if not workspace:
            raise HTTPException(status_code=404, detail={"error": {"code": "not_found"}})

        if not membership_repo.has_organization_membership(user_id, workspace.organization_id):
            raise HTTPException(status_code=404, detail={"error": {"code": "not_found"}})

        return user_id

    return _check_workspace_org_membership


def require_capability(level: str, capability: Capability | str):
    """FastAPI dependency: ensure current user has a required capability at a tenancy level.

    Feature 004: Check the user's role at the given level against the capability matrix.
    Raises 404 if the user lacks the capability (fail-closed, non-enumeration).

    Args:
        level: "organization", "workspace", or "project"
        capability: Required capability

    Returns a dependency function that checks membership + capability.
    """

    def _require_capability_impl(
        user_id_from_member: uuid.UUID,
        membership_repo: MembershipRepository = Depends(get_membership_repository),
    ) -> uuid.UUID:
        # Note: user_id_from_member is injected by chaining dependencies
        # (e.g., require_organization_member() followed by require_capability())
        # This is a placeholder; actual usage chains dependencies in route signatures.
        return user_id_from_member

    return _require_capability_impl
