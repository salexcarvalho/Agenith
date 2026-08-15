"""Structural test (feature 015, T043, FR-014/SC-005): confirms nothing in the speckit backend
module references triggering an actual implementation step — no Claude Code execution, no
`/speckit.tasks` (or any `/speckit.*` slash-command) trigger, no subprocess/CLI invocation of an
external developer tool. This feature only prepares/exports reviewable content.
"""
import pathlib

import agenith.speckit

_FORBIDDEN_SUBSTRINGS = (
    "claude code",
    "claude_code",
    "/speckit.tasks",
    "/speckit.plan",
    "/speckit.implement",
    "subprocess",
    "os.system",
)


class TestNoAutonomousImplementation:
    def test_module_source_contains_no_implementation_trigger(self):
        module_dir = pathlib.Path(agenith.speckit.__file__).parent
        offending = []
        for path in module_dir.rglob("*.py"):
            text = path.read_text().lower()
            for needle in _FORBIDDEN_SUBSTRINGS:
                if needle in text:
                    offending.append((str(path), needle))
        assert offending == [], f"Found autonomous-implementation references: {offending}"
