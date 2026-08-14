"""Tests for capability_matrix (feature 004, T017)."""
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import (
    OrganizationRole,
    ProjectRole,
    WorkspaceRole,
)


class TestCapabilityMatrix:
    """Test capability matrix table-driven assertions (T017)."""

    def test_organization_owner_has_all_org_capabilities(self):
        """Organization OWNER has full assignment + workspace + creation capabilities."""
        assert has_capability("organization", OrganizationRole.OWNER, Capability.ASSIGN_ORG_ROLE)
        assert has_capability(
            "organization", OrganizationRole.OWNER, Capability.ASSIGN_WORKSPACE_ROLE
        )
        assert has_capability("organization", OrganizationRole.OWNER, Capability.CREATE_WORKSPACE)

    def test_organization_admin_lacks_org_assignment(self):
        """Organization ADMIN lacks ASSIGN_ORG_ROLE but has workspace/creation."""
        assert not has_capability(
            "organization", OrganizationRole.ADMIN, Capability.ASSIGN_ORG_ROLE
        )
        assert has_capability(
            "organization", OrganizationRole.ADMIN, Capability.ASSIGN_WORKSPACE_ROLE
        )
        assert has_capability("organization", OrganizationRole.ADMIN, Capability.CREATE_WORKSPACE)

    def test_organization_member_has_no_capabilities(self):
        """Organization MEMBER has no capabilities (read-only)."""
        assert not has_capability("organization", OrganizationRole.MEMBER, Capability.ASSIGN_ORG_ROLE)
        assert not has_capability(
            "organization", OrganizationRole.MEMBER, Capability.ASSIGN_WORKSPACE_ROLE
        )
        assert not has_capability(
            "organization", OrganizationRole.MEMBER, Capability.CREATE_WORKSPACE
        )

    def test_workspace_owner_has_member_assignment_and_create(self):
        """Workspace OWNER has member assignment and project creation."""
        assert has_capability(
            "workspace", WorkspaceRole.OWNER, Capability.ASSIGN_WORKSPACE_MEMBER_ROLE
        )
        assert has_capability("workspace", WorkspaceRole.OWNER, Capability.CREATE_PROJECT)

    def test_workspace_admin_has_member_assignment_and_create(self):
        """Workspace ADMIN has member assignment and project creation."""
        assert has_capability(
            "workspace", WorkspaceRole.ADMIN, Capability.ASSIGN_WORKSPACE_MEMBER_ROLE
        )
        assert has_capability("workspace", WorkspaceRole.ADMIN, Capability.CREATE_PROJECT)

    def test_workspace_member_has_create_only(self):
        """Workspace MEMBER can create projects but not manage members."""
        assert not has_capability(
            "workspace", WorkspaceRole.MEMBER, Capability.ASSIGN_WORKSPACE_MEMBER_ROLE
        )
        assert has_capability("workspace", WorkspaceRole.MEMBER, Capability.CREATE_PROJECT)

    def test_workspace_viewer_has_no_capabilities(self):
        """Workspace VIEWER has no capabilities (read-only)."""
        assert not has_capability(
            "workspace", WorkspaceRole.VIEWER, Capability.ASSIGN_WORKSPACE_MEMBER_ROLE
        )
        assert not has_capability("workspace", WorkspaceRole.VIEWER, Capability.CREATE_PROJECT)

    def test_project_manager_has_invitation_and_assignment_capabilities(self):
        """Project PROJECT_MANAGER has full invitation and role-assignment capabilities."""
        assert has_capability("project", ProjectRole.PROJECT_MANAGER, Capability.PROPOSE_INVITATION)
        assert has_capability("project", ProjectRole.PROJECT_MANAGER, Capability.APPROVE_INVITATION)
        assert has_capability("project", ProjectRole.PROJECT_MANAGER, Capability.REJECT_INVITATION)
        assert has_capability("project", ProjectRole.PROJECT_MANAGER, Capability.ASSIGN_PROJECT_ROLE)
        assert has_capability(
            "project", ProjectRole.PROJECT_MANAGER, Capability.REVOKE_PROJECT_MEMBER
        )
        assert has_capability("project", ProjectRole.PROJECT_MANAGER, Capability.CANCEL_INVITATION)

    def test_project_editor_has_invite_only(self):
        """Project EDITOR can propose invitations only."""
        assert has_capability("project", ProjectRole.EDITOR, Capability.PROPOSE_INVITATION)
        assert not has_capability("project", ProjectRole.EDITOR, Capability.APPROVE_INVITATION)
        assert not has_capability("project", ProjectRole.EDITOR, Capability.REJECT_INVITATION)
        assert not has_capability("project", ProjectRole.EDITOR, Capability.ASSIGN_PROJECT_ROLE)

    def test_project_member_has_invite_only(self):
        """Project MEMBER can propose invitations only."""
        assert has_capability("project", ProjectRole.MEMBER, Capability.PROPOSE_INVITATION)
        assert not has_capability("project", ProjectRole.MEMBER, Capability.APPROVE_INVITATION)

    def test_project_viewer_has_no_capabilities(self):
        """Project VIEWER has no capabilities (read-only)."""
        assert not has_capability("project", ProjectRole.VIEWER, Capability.PROPOSE_INVITATION)
        assert not has_capability("project", ProjectRole.VIEWER, Capability.APPROVE_INVITATION)

    def test_undefined_combination_returns_false_fail_closed(self):
        """Any undefined (level, role, capability) combination returns False (fail-closed)."""
        # Undefined level
        assert not has_capability("invalid_level", OrganizationRole.OWNER, Capability.ASSIGN_ORG_ROLE)
        # Undefined role at a level
        assert not has_capability("organization", "INVALID_ROLE", Capability.ASSIGN_ORG_ROLE)
        # Undefined capability
        assert not has_capability("organization", OrganizationRole.OWNER, "INVALID_CAPABILITY")

    def test_string_role_and_capability_work_same_as_enum(self):
        """Both enum and string representation of role/capability work."""
        # Using string role value
        assert has_capability("organization", "OWNER", Capability.ASSIGN_ORG_ROLE)
        # Using string capability value
        assert has_capability("organization", OrganizationRole.OWNER, "assign_org_role")
        # Both as strings
        assert has_capability("organization", "OWNER", "assign_org_role")
