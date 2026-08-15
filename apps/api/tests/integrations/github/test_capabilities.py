from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import OrganizationRole, ProjectRole


class TestGithubCapabilities:
    def test_org_owner_has_connect_capability(self):
        assert has_capability("organization", OrganizationRole.OWNER, Capability.INTEGRATIONS_GITHUB_CONNECT)

    def test_non_owner_org_roles_lack_connect_capability(self):
        assert not has_capability("organization", OrganizationRole.ADMIN, Capability.INTEGRATIONS_GITHUB_CONNECT)
        assert not has_capability("organization", OrganizationRole.MEMBER, Capability.INTEGRATIONS_GITHUB_CONNECT)

    def test_project_manager_editor_member_have_link_and_create_capabilities(self):
        for role in (ProjectRole.PROJECT_MANAGER, ProjectRole.EDITOR, ProjectRole.MEMBER):
            assert has_capability("project", role, Capability.INTEGRATIONS_GITHUB_LINK)
            assert has_capability("project", role, Capability.INTEGRATIONS_GITHUB_CREATE_ISSUE)

    def test_viewer_lacks_link_and_create_capabilities(self):
        assert not has_capability("project", ProjectRole.VIEWER, Capability.INTEGRATIONS_GITHUB_LINK)
        assert not has_capability("project", ProjectRole.VIEWER, Capability.INTEGRATIONS_GITHUB_CREATE_ISSUE)
