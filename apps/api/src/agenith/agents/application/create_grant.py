"""Creates an explicit cross-project memory access grant (feature 014, FR-006/FR-009).

"Authorized administrator" (spec.md Assumptions) requires governing access to BOTH the source
and target Project's scope: a Workspace OWNER whose Workspace contains both Projects, or an
Organization OWNER whose Organization contains both Projects' Workspaces. Shared Workspace/
Organization membership alone is NOT sufficient (FR-015) — the actor must hold the OWNER role at
whichever shared scope governs both Projects.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.record_audit_entry import record_audit_entry
from agenith.agents.domain.entities import MemoryAccessGrant
from agenith.agents.domain.errors import GrantAuthorityDenied
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.memberships.domain.entities import (
    AuthorizationAuditEventType,
    OrganizationRole,
    WorkspaceRole,
)
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


def _has_dual_scope_authority(
    db: DbSession, actor_user_id: uuid.UUID, source_project_id: uuid.UUID, target_project_id: uuid.UUID
) -> bool:
    project_repo = ProjectRepository(db)
    workspace_repo = WorkspaceRepository(db)
    membership_repo = MembershipRepository(db)

    source_project = project_repo.get_by_id(source_project_id)
    target_project = project_repo.get_by_id(target_project_id)
    if source_project is None or target_project is None:
        return False

    if source_project.workspace_id == target_project.workspace_id:
        membership = membership_repo.get_workspace_membership(actor_user_id, source_project.workspace_id)
        if membership is not None and membership.role == WorkspaceRole.OWNER:
            return True

    source_workspace = workspace_repo.get_by_id(source_project.workspace_id)
    target_workspace = workspace_repo.get_by_id(target_project.workspace_id)
    if source_workspace is None or target_workspace is None:
        return False

    if source_workspace.organization_id == target_workspace.organization_id:
        org_membership = membership_repo.get_organization_membership(actor_user_id, source_workspace.organization_id)
        if org_membership is not None and org_membership.role == OrganizationRole.OWNER:
            return True

    return False


def create_grant(
    db: DbSession,
    actor_user_id: uuid.UUID,
    source_project_id: uuid.UUID,
    target_project_id: uuid.UUID,
    reason: str,
) -> MemoryAccessGrant:
    if not _has_dual_scope_authority(db, actor_user_id, source_project_id, target_project_id):
        raise GrantAuthorityDenied()

    repo = AgentRepository(db)
    grant = repo.create_grant(
        source_project_id=source_project_id, target_project_id=target_project_id, granted_by=actor_user_id, reason=reason
    )
    record_audit_entry(
        db,
        AuthorizationAuditEventType.MEMORY_GRANT_CREATED,
        actor_user_id,
        source_project_id,
        event_metadata={"target_project_id": str(target_project_id), "grant_id": str(grant.id), "reason": reason},
    )
    return grant
