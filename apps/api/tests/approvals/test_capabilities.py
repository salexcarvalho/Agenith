from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import OrganizationRole, ProjectRole, WorkspaceRole


class TestApprovalCapabilities:
    def test_organization_owner_can_manage_policy(self):
        assert has_capability("organization", OrganizationRole.OWNER, Capability.APPROVAL_POLICY_MANAGE)

    def test_organization_member_cannot_manage_policy(self):
        assert not has_capability("organization", OrganizationRole.MEMBER, Capability.APPROVAL_POLICY_MANAGE)

    def test_workspace_owner_and_admin_can_manage_policy(self):
        assert has_capability("workspace", WorkspaceRole.OWNER, Capability.APPROVAL_POLICY_MANAGE)
        assert has_capability("workspace", WorkspaceRole.ADMIN, Capability.APPROVAL_POLICY_MANAGE)

    def test_workspace_member_and_viewer_cannot_manage_policy(self):
        assert not has_capability("workspace", WorkspaceRole.MEMBER, Capability.APPROVAL_POLICY_MANAGE)
        assert not has_capability("workspace", WorkspaceRole.VIEWER, Capability.APPROVAL_POLICY_MANAGE)

    def test_project_manager_can_manage_policy_and_decide(self):
        assert has_capability("project", ProjectRole.PROJECT_MANAGER, Capability.APPROVAL_POLICY_MANAGE)
        assert has_capability("project", ProjectRole.PROJECT_MANAGER, Capability.APPROVAL_DECIDE)

    def test_project_viewer_cannot_manage_policy_or_decide(self):
        assert not has_capability("project", ProjectRole.VIEWER, Capability.APPROVAL_POLICY_MANAGE)
        assert not has_capability("project", ProjectRole.VIEWER, Capability.APPROVAL_DECIDE)
