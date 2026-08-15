"""Tests for the Task capability-matrix extension (feature 007, T011/T016)."""

from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import ProjectRole

TASK_CAPABILITIES = (Capability.TASK_CREATE, Capability.TASK_EDIT, Capability.TASK_MOVE)


class TestTaskCapabilities:
    def test_project_manager_has_all_task_capabilities(self):
        for cap in (*TASK_CAPABILITIES, Capability.TASK_COMMENT):
            assert has_capability("project", ProjectRole.PROJECT_MANAGER, cap)

    def test_editor_has_all_task_capabilities(self):
        for cap in (*TASK_CAPABILITIES, Capability.TASK_COMMENT):
            assert has_capability("project", ProjectRole.EDITOR, cap)

    def test_member_has_all_task_capabilities(self):
        for cap in (*TASK_CAPABILITIES, Capability.TASK_COMMENT):
            assert has_capability("project", ProjectRole.MEMBER, cap)

    def test_viewer_can_comment_but_not_create_edit_move(self):
        assert has_capability("project", ProjectRole.VIEWER, Capability.TASK_COMMENT)
        for cap in TASK_CAPABILITIES:
            assert not has_capability("project", ProjectRole.VIEWER, cap)

    def test_undefined_role_fails_closed(self):
        assert not has_capability("project", "NOT_A_ROLE", Capability.TASK_CREATE)
