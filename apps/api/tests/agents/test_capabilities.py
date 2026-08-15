from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import ProjectRole


def test_pm_editor_member_have_agent_enable_and_run():
    for role in (ProjectRole.PROJECT_MANAGER, ProjectRole.EDITOR, ProjectRole.MEMBER):
        assert has_capability("project", role, Capability.AGENT_ENABLE)
        assert has_capability("project", role, Capability.AGENT_RUN)
        assert has_capability("project", role, Capability.AGENT_RUN_VIEW)


def test_viewer_can_view_runs_but_not_enable_or_start():
    assert has_capability("project", ProjectRole.VIEWER, Capability.AGENT_RUN_VIEW)
    assert not has_capability("project", ProjectRole.VIEWER, Capability.AGENT_ENABLE)
    assert not has_capability("project", ProjectRole.VIEWER, Capability.AGENT_RUN)
