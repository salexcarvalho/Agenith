"""Unit tests for the brainstorm capability matrix extension (feature 009, T009)."""
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import ProjectRole


class TestBrainstormCapabilities:
    def test_project_manager_editor_member_have_full_brainstorm_capabilities(self):
        for role in (ProjectRole.PROJECT_MANAGER, ProjectRole.EDITOR, ProjectRole.MEMBER):
            for capability in (
                Capability.BRAINSTORM_VIEW,
                Capability.BRAINSTORM_CARD_CREATE,
                Capability.BRAINSTORM_CARD_EDIT,
                Capability.BRAINSTORM_CARD_DELETE,
                Capability.BRAINSTORM_EDGE_MANAGE,
            ):
                assert has_capability("project", role, capability), f"{role} should have {capability}"

    def test_viewer_can_only_view(self):
        assert has_capability("project", ProjectRole.VIEWER, Capability.BRAINSTORM_VIEW)
        for capability in (
            Capability.BRAINSTORM_CARD_CREATE,
            Capability.BRAINSTORM_CARD_EDIT,
            Capability.BRAINSTORM_CARD_DELETE,
            Capability.BRAINSTORM_EDGE_MANAGE,
        ):
            assert not has_capability("project", ProjectRole.VIEWER, capability)

    def test_undefined_combination_fails_closed(self):
        assert not has_capability("organization", ProjectRole.VIEWER, Capability.BRAINSTORM_VIEW)
