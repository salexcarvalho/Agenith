"""Role-capability matrix for RBAC authorization (feature 004).

Defines which capabilities are granted to which roles at each tenancy level.
Fail-closed: any undefined (level, role, capability) returns False.
"""
from enum import Enum

from agenith.memberships.domain.entities import (
    OrganizationRole,
    ProjectRole,
    WorkspaceRole,
)


class Capability(str, Enum):
    """Authorization capabilities."""

    # Organization-level capabilities
    ASSIGN_ORG_ROLE = "assign_org_role"
    ASSIGN_WORKSPACE_ROLE = "assign_workspace_role"
    CREATE_WORKSPACE = "create_workspace"

    # Workspace-level capabilities
    ASSIGN_WORKSPACE_MEMBER_ROLE = "assign_workspace_member_role"
    CREATE_PROJECT = "create_project"

    # Project-level capabilities
    PROPOSE_INVITATION = "propose_invitation"
    APPROVE_INVITATION = "approve_invitation"
    REJECT_INVITATION = "reject_invitation"
    ASSIGN_PROJECT_ROLE = "assign_project_role"
    REVOKE_PROJECT_MEMBER = "revoke_project_member"
    CANCEL_INVITATION = "cancel_invitation"


# Capability matrix: (level, role) -> set of capabilities
_MATRIX: dict[tuple[str, str], set[str]] = {
    # Organization level
    ("organization", OrganizationRole.OWNER): {
        Capability.ASSIGN_ORG_ROLE,
        Capability.ASSIGN_WORKSPACE_ROLE,
        Capability.CREATE_WORKSPACE,
    },
    ("organization", OrganizationRole.ADMIN): {
        Capability.ASSIGN_WORKSPACE_ROLE,
        Capability.CREATE_WORKSPACE,
    },
    ("organization", OrganizationRole.MEMBER): set(),
    # Workspace level
    ("workspace", WorkspaceRole.OWNER): {
        Capability.ASSIGN_WORKSPACE_MEMBER_ROLE,
        Capability.CREATE_PROJECT,
    },
    ("workspace", WorkspaceRole.ADMIN): {
        Capability.ASSIGN_WORKSPACE_MEMBER_ROLE,
        Capability.CREATE_PROJECT,
    },
    ("workspace", WorkspaceRole.MEMBER): {
        Capability.CREATE_PROJECT,
    },
    ("workspace", WorkspaceRole.VIEWER): set(),
    # Project level
    ("project", ProjectRole.PROJECT_MANAGER): {
        Capability.PROPOSE_INVITATION,
        Capability.APPROVE_INVITATION,
        Capability.REJECT_INVITATION,
        Capability.ASSIGN_PROJECT_ROLE,
        Capability.REVOKE_PROJECT_MEMBER,
        Capability.CANCEL_INVITATION,
    },
    ("project", ProjectRole.EDITOR): {
        Capability.PROPOSE_INVITATION,
    },
    ("project", ProjectRole.MEMBER): {
        Capability.PROPOSE_INVITATION,
    },
    ("project", ProjectRole.VIEWER): set(),
}


def has_capability(level: str, role: str | Enum, capability: str | Capability) -> bool:
    """Check if a role has a capability at a given tenancy level.

    Args:
        level: "organization", "workspace", or "project"
        role: Role enum value (or string representation)
        capability: Capability enum value (or string representation)

    Returns:
        True if the role has the capability, False otherwise (fail-closed default).
    """
    # Normalize role and capability to strings for lookup
    role_str = role.value if isinstance(role, Enum) else role
    capability_str = capability.value if isinstance(capability, Enum) else capability

    key = (level, role_str)
    if key not in _MATRIX:
        return False

    return capability_str in _MATRIX[key]
