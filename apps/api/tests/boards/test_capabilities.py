"""Tests for the Board capability-matrix extension (feature 007, T011/T016)."""

from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import ProjectRole

BOARD_CAPABILITIES = (Capability.BOARD_CREATE, Capability.BOARD_EDIT)


class TestBoardCapabilities:
    def test_project_manager_has_all_board_capabilities(self):
        for cap in BOARD_CAPABILITIES:
            assert has_capability("project", ProjectRole.PROJECT_MANAGER, cap)

    def test_editor_has_all_board_capabilities(self):
        for cap in BOARD_CAPABILITIES:
            assert has_capability("project", ProjectRole.EDITOR, cap)

    def test_member_has_all_board_capabilities(self):
        for cap in BOARD_CAPABILITIES:
            assert has_capability("project", ProjectRole.MEMBER, cap)

    def test_viewer_cannot_create_or_edit_boards(self):
        for cap in BOARD_CAPABILITIES:
            assert not has_capability("project", ProjectRole.VIEWER, cap)

    def test_undefined_role_fails_closed(self):
        assert not has_capability("project", "NOT_A_ROLE", Capability.BOARD_CREATE)

    def test_existing_idea_capabilities_unaffected(self):
        """Additive extension: 006's existing capabilities are untouched."""
        assert has_capability("project", ProjectRole.PROJECT_MANAGER, Capability.IDEA_CREATE)
        assert has_capability("project", ProjectRole.VIEWER, Capability.IDEA_COMMENT)
