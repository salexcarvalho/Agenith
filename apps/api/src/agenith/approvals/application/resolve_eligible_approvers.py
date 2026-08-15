"""Resolves eligible approvers for a pending request, including escalation (feature 013, FR-007,
FR-008, T010).

Standard resolution: the Project's PROJECT_MANAGER(s) plus any member with
`ProjectMembership.approver = true` (004's existing RBAC data, reused as-is — no new role/flag).
Excludes the initiating actor. When that exclusion yields zero eligible approvers, escalates to
the parent Workspace's OWNER/ADMIN, then to the Organization's OWNER if the Workspace has none
either (human-confirmed deadlock-resolution decision, spec.md Clarifications).

Evaluated at decision-attempt time, not request-creation time (Edge Cases) — this function is
called fresh by `decide_request.py`, not cached on the request.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.domain.entities import OrganizationRole, ProjectRole, WorkspaceRole
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


def resolve_eligible_approvers(
    db: DbSession, project_id: uuid.UUID, initiating_actor_id: uuid.UUID
) -> list[uuid.UUID]:
    membership_repo = MembershipRepository(db)

    project_members = membership_repo.list_project_members(project_id)
    eligible = [
        m.user_id
        for m in project_members
        if (m.role == ProjectRole.PROJECT_MANAGER or m.approver) and m.user_id != initiating_actor_id
    ]
    if eligible:
        return eligible

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace_members = membership_repo.list_workspace_members(project.workspace_id)
    eligible = [
        m.user_id
        for m in workspace_members
        if m.role in (WorkspaceRole.OWNER, WorkspaceRole.ADMIN) and m.user_id != initiating_actor_id
    ]
    if eligible:
        return eligible

    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None
    org_members = membership_repo.list_organization_members(workspace.organization_id)
    return [
        m.user_id
        for m in org_members
        if m.role == OrganizationRole.OWNER and m.user_id != initiating_actor_id
    ]
