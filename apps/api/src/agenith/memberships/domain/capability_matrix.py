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

    # Idea capabilities (feature 006, additive)
    IDEA_CREATE = "idea:create"
    IDEA_EDIT = "idea:edit"
    IDEA_TRANSITION = "idea:transition"
    IDEA_COMMENT = "idea:comment"
    IDEA_ARCHIVE = "idea:archive"

    # Board/Task capabilities (feature 007, additive)
    BOARD_CREATE = "board:create"
    BOARD_EDIT = "board:edit"
    TASK_CREATE = "task:create"
    TASK_EDIT = "task:edit"
    TASK_MOVE = "task:move"
    TASK_COMMENT = "task:comment"

    # File capabilities (feature 008, additive)
    FILE_UPLOAD = "file:upload"
    FILE_DOWNLOAD = "file:download"
    FILE_DELETE = "file:delete"

    # Brainstorm capabilities (feature 009, additive)
    BRAINSTORM_VIEW = "brainstorm:view"
    BRAINSTORM_CARD_CREATE = "brainstorm:card:create"
    BRAINSTORM_CARD_EDIT = "brainstorm:card:edit"
    BRAINSTORM_CARD_DELETE = "brainstorm:card:delete"
    BRAINSTORM_EDGE_MANAGE = "brainstorm:edge:manage"

    # AI provider/catalog capabilities (feature 010, additive)
    AI_CREDENTIAL_MANAGE = "ai:credential:manage"
    AI_CATALOG_VIEW = "ai:catalog:view"
    AI_OVERRIDE_MANAGE = "ai:override:manage"

    # Agent/Skill/Run capabilities (feature 012, additive)
    AGENT_ENABLE = "agent:enable"
    AGENT_RUN = "agent:run"
    AGENT_RUN_VIEW = "agent:run:view"

    # Approval Engine capabilities (feature 013, additive)
    APPROVAL_POLICY_MANAGE = "approval:policy:manage"
    APPROVAL_DECIDE = "approval:decide"

    # Project Memory capabilities (feature 014, additive)
    MEMORY_MANAGE = "memory:manage"

    # SpecKit Product Integration capabilities (feature 015, additive)
    SPECKIT_CONTEXT_MANAGE = "speckit:context:manage"
    SPECKIT_EXPORT_REQUEST = "speckit:export:request"

    # GitHub Integration capabilities (feature 016, additive)
    INTEGRATIONS_GITHUB_CONNECT = "integrations:github:connect"
    INTEGRATIONS_GITHUB_LINK = "integrations:github:link"
    INTEGRATIONS_GITHUB_CREATE_ISSUE = "integrations:github:create_issue"


# Capability matrix: (level, role) -> set of capabilities
_MATRIX: dict[tuple[str, str], set[str]] = {
    # Organization level
    ("organization", OrganizationRole.OWNER): {
        Capability.ASSIGN_ORG_ROLE,
        Capability.ASSIGN_WORKSPACE_ROLE,
        Capability.CREATE_WORKSPACE,
        Capability.AI_CREDENTIAL_MANAGE,
        Capability.AI_CATALOG_VIEW,
        Capability.APPROVAL_POLICY_MANAGE,
        Capability.INTEGRATIONS_GITHUB_CONNECT,
    },
    ("organization", OrganizationRole.ADMIN): {
        Capability.ASSIGN_ORG_ROLE,
        Capability.ASSIGN_WORKSPACE_ROLE,
        Capability.CREATE_WORKSPACE,
        Capability.AI_CATALOG_VIEW,
    },
    ("organization", OrganizationRole.MEMBER): {
        Capability.AI_CATALOG_VIEW,
    },
    # Workspace level
    ("workspace", WorkspaceRole.OWNER): {
        Capability.ASSIGN_WORKSPACE_MEMBER_ROLE,
        Capability.CREATE_PROJECT,
        Capability.AI_OVERRIDE_MANAGE,
        Capability.APPROVAL_POLICY_MANAGE,
    },
    ("workspace", WorkspaceRole.ADMIN): {
        Capability.ASSIGN_WORKSPACE_MEMBER_ROLE,
        Capability.CREATE_PROJECT,
        Capability.AI_OVERRIDE_MANAGE,
        Capability.APPROVAL_POLICY_MANAGE,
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
        Capability.IDEA_CREATE,
        Capability.IDEA_EDIT,
        Capability.IDEA_TRANSITION,
        Capability.IDEA_COMMENT,
        Capability.IDEA_ARCHIVE,
        Capability.BOARD_CREATE,
        Capability.BOARD_EDIT,
        Capability.TASK_CREATE,
        Capability.TASK_EDIT,
        Capability.TASK_MOVE,
        Capability.TASK_COMMENT,
        Capability.FILE_UPLOAD,
        Capability.FILE_DOWNLOAD,
        Capability.FILE_DELETE,
        Capability.BRAINSTORM_VIEW,
        Capability.BRAINSTORM_CARD_CREATE,
        Capability.BRAINSTORM_CARD_EDIT,
        Capability.BRAINSTORM_CARD_DELETE,
        Capability.BRAINSTORM_EDGE_MANAGE,
        Capability.AGENT_ENABLE,
        Capability.AGENT_RUN,
        Capability.AGENT_RUN_VIEW,
        Capability.APPROVAL_POLICY_MANAGE,
        Capability.APPROVAL_DECIDE,
        Capability.MEMORY_MANAGE,
        Capability.SPECKIT_CONTEXT_MANAGE,
        Capability.SPECKIT_EXPORT_REQUEST,
        Capability.INTEGRATIONS_GITHUB_LINK,
        Capability.INTEGRATIONS_GITHUB_CREATE_ISSUE,
    },
    ("project", ProjectRole.EDITOR): {
        Capability.PROPOSE_INVITATION,
        Capability.IDEA_CREATE,
        Capability.IDEA_EDIT,
        Capability.IDEA_TRANSITION,
        Capability.IDEA_COMMENT,
        Capability.IDEA_ARCHIVE,
        Capability.BOARD_CREATE,
        Capability.BOARD_EDIT,
        Capability.TASK_CREATE,
        Capability.TASK_EDIT,
        Capability.TASK_MOVE,
        Capability.TASK_COMMENT,
        Capability.FILE_UPLOAD,
        Capability.FILE_DOWNLOAD,
        Capability.FILE_DELETE,
        Capability.BRAINSTORM_VIEW,
        Capability.BRAINSTORM_CARD_CREATE,
        Capability.BRAINSTORM_CARD_EDIT,
        Capability.BRAINSTORM_CARD_DELETE,
        Capability.BRAINSTORM_EDGE_MANAGE,
        Capability.AGENT_ENABLE,
        Capability.AGENT_RUN,
        Capability.AGENT_RUN_VIEW,
        Capability.MEMORY_MANAGE,
        Capability.SPECKIT_CONTEXT_MANAGE,
        Capability.SPECKIT_EXPORT_REQUEST,
        Capability.INTEGRATIONS_GITHUB_LINK,
        Capability.INTEGRATIONS_GITHUB_CREATE_ISSUE,
    },
    ("project", ProjectRole.MEMBER): {
        Capability.PROPOSE_INVITATION,
        Capability.IDEA_CREATE,
        Capability.IDEA_EDIT,
        Capability.IDEA_TRANSITION,
        Capability.IDEA_COMMENT,
        Capability.IDEA_ARCHIVE,
        Capability.BOARD_CREATE,
        Capability.BOARD_EDIT,
        Capability.TASK_CREATE,
        Capability.TASK_EDIT,
        Capability.TASK_MOVE,
        Capability.TASK_COMMENT,
        Capability.FILE_UPLOAD,
        Capability.FILE_DOWNLOAD,
        Capability.FILE_DELETE,
        Capability.BRAINSTORM_VIEW,
        Capability.BRAINSTORM_CARD_CREATE,
        Capability.BRAINSTORM_CARD_EDIT,
        Capability.BRAINSTORM_CARD_DELETE,
        Capability.BRAINSTORM_EDGE_MANAGE,
        Capability.AGENT_ENABLE,
        Capability.AGENT_RUN,
        Capability.AGENT_RUN_VIEW,
        Capability.MEMORY_MANAGE,
        Capability.SPECKIT_CONTEXT_MANAGE,
        Capability.SPECKIT_EXPORT_REQUEST,
        Capability.INTEGRATIONS_GITHUB_LINK,
        Capability.INTEGRATIONS_GITHUB_CREATE_ISSUE,
    },
    ("project", ProjectRole.GUEST): {
        # ADR-0015 §2-§3: exactly these four — brainstorm participation plus idea comments.
        # No agent-run visibility, no files, nothing else; the matrix's fail-closed default
        # is the rest of the contract.
        Capability.BRAINSTORM_VIEW,
        Capability.BRAINSTORM_CARD_CREATE,
        Capability.BRAINSTORM_CARD_EDIT,
        Capability.IDEA_COMMENT,
    },
    ("project", ProjectRole.VIEWER): {
        # Viewers may discuss and download but not create/edit/move/archive/upload/delete.
        # Viewers may inspect agent run timelines (FR-010: "any authorized Project member")
        # but not enable agents or start new runs (an action, like every other mutation).
        Capability.IDEA_COMMENT,
        Capability.TASK_COMMENT,
        Capability.FILE_DOWNLOAD,
        Capability.BRAINSTORM_VIEW,
        Capability.AGENT_RUN_VIEW,
    },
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
