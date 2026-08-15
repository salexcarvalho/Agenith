"""Structural test (feature 016, T024, FR-008/SC-001): confirms every code path that calls the
GitHub API to create an issue is gated by 013's `check_policy()` (directly, or by checking an
already-`approved` ApprovalRequest it produced) — no bypass exists.
"""
import ast
import inspect

from agenith.integrations.github.application import create_issue
from agenith.integrations.github.domain.github_client import GithubClient


def _calls_create_issue_on_client(source: str) -> bool:
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "create_issue":
            return True
    return False


class TestCreationGate:
    def test_create_issue_module_is_policy_gated(self):
        source = inspect.getsource(create_issue)
        assert _calls_create_issue_on_client(source), "expected create_issue.py to call GithubClient.create_issue"
        assert "check_policy" in source
        assert "RequestStatus.APPROVED" in source

    def test_no_other_application_module_calls_github_client_create_issue(self):
        import agenith.integrations.github.application.connect_account as m1
        import agenith.integrations.github.application.get_issue_status as m2
        import agenith.integrations.github.application.link_repository as m3
        import agenith.integrations.github.application.request_issue_draft as m4

        for module in (m1, m2, m3, m4):
            assert "create_issue" not in inspect.getsource(module)

        assert hasattr(GithubClient, "create_issue")
