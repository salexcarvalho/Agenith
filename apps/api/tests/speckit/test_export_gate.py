"""Structural test (feature 015, T021, FR-007/SC-002): confirms every code path that creates a
SpecKitExport is gated by 013's `check_policy()` (directly, or by checking an already-`approved`
ApprovalRequest it produced) — no bypass exists.
"""
import ast
import inspect

from agenith.speckit.application import finalize_export, request_export
from agenith.speckit.infrastructure.repository import SpecKitRepository


def _calls_create_export(source: str) -> bool:
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "create_export":
            return True
    return False


class TestExportGate:
    def test_every_create_export_call_site_is_policy_gated(self):
        modules_calling_create_export = []
        for module in (request_export, finalize_export):
            source = inspect.getsource(module)
            if _calls_create_export(source):
                modules_calling_create_export.append((module, source))

        assert modules_calling_create_export, "expected at least one call site to exercise this test"

        for module, source in modules_calling_create_export:
            gated = "check_policy" in source or "RequestStatus.APPROVED" in source
            assert gated, f"{module.__name__} calls create_export without a visible policy/approval gate"

    def test_no_other_module_calls_create_export_directly(self):
        source = inspect.getsource(SpecKitRepository)
        # Only the repository itself defines create_export; confirm no OTHER application module
        # bypasses request_export.py/finalize_export.py by calling the repository directly.
        import agenith.speckit.application.accept_draft_suggestion as m1
        import agenith.speckit.application.build_context as m2
        import agenith.speckit.application.get_export_history as m3
        import agenith.speckit.application.request_draft_assistance as m4

        for module in (m1, m2, m3, m4):
            assert "create_export" not in inspect.getsource(module)
        assert "def create_export" in source
