from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import ProjectRole


class TestSpeckitCapabilities:
    def test_project_manager_editor_member_have_speckit_capabilities(self):
        for role in (ProjectRole.PROJECT_MANAGER, ProjectRole.EDITOR, ProjectRole.MEMBER):
            assert has_capability("project", role, Capability.SPECKIT_CONTEXT_MANAGE)
            assert has_capability("project", role, Capability.SPECKIT_EXPORT_REQUEST)

    def test_viewer_lacks_speckit_capabilities(self):
        assert not has_capability("project", ProjectRole.VIEWER, Capability.SPECKIT_CONTEXT_MANAGE)
        assert not has_capability("project", ProjectRole.VIEWER, Capability.SPECKIT_EXPORT_REQUEST)
