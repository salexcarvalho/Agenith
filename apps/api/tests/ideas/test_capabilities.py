"""Tests for the Idea capability-matrix extension (feature 006, T011)."""

from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import ProjectRole

IDEA_CAPABILITIES = (
    Capability.IDEA_CREATE,
    Capability.IDEA_EDIT,
    Capability.IDEA_TRANSITION,
    Capability.IDEA_ARCHIVE,
)


class TestIdeaCapabilities:
    def test_project_manager_has_all_idea_capabilities(self):
        for cap in (*IDEA_CAPABILITIES, Capability.IDEA_COMMENT):
            assert has_capability("project", ProjectRole.PROJECT_MANAGER, cap)

    def test_editor_has_all_idea_capabilities(self):
        for cap in (*IDEA_CAPABILITIES, Capability.IDEA_COMMENT):
            assert has_capability("project", ProjectRole.EDITOR, cap)

    def test_member_has_all_idea_capabilities(self):
        for cap in (*IDEA_CAPABILITIES, Capability.IDEA_COMMENT):
            assert has_capability("project", ProjectRole.MEMBER, cap)

    def test_viewer_can_comment_but_not_create_edit_transition_archive(self):
        assert has_capability("project", ProjectRole.VIEWER, Capability.IDEA_COMMENT)
        for cap in IDEA_CAPABILITIES:
            assert not has_capability("project", ProjectRole.VIEWER, cap)

    def test_undefined_role_fails_closed(self):
        assert not has_capability("project", "NOT_A_ROLE", Capability.IDEA_CREATE)

    def test_existing_invitation_capabilities_unaffected(self):
        """Additive extension: 004's existing capabilities are untouched (research.md Decision 2)."""
        assert has_capability("project", ProjectRole.PROJECT_MANAGER, Capability.APPROVE_INVITATION)
        assert has_capability("project", ProjectRole.EDITOR, Capability.PROPOSE_INVITATION)
        assert not has_capability("project", ProjectRole.VIEWER, Capability.PROPOSE_INVITATION)
