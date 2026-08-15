"""Structural immutability test (feature 015, T010, FR-003/FR-013).

spec.md's FR-003 explicitly clarifies that `content_snapshot` MAY be amended pre-export (accepting
a draft suggestion is part of composing the context, not a retroactive change to the Idea/Task
source data) — so "no update method for content_snapshot" (tasks.md's literal T010 wording) would
contradict FR-003's own clarification and the contract's documented decide-suggestion behavior.
The real, non-contradictory guarantee this test enforces: (1) no repository method can RE-DERIVE
content_snapshot from the live Idea/Task tables after creation (no method accepts idea_ids/task_ids
except `create_context`) — the snapshot's independence from its SOURCE data is what FR-003 actually
protects; (2) `export_content` has zero update methods at all, since FR-013 makes exports fully
immutable post-creation with no equivalent "pre-finalization composition" exception.
"""
import inspect

from agenith.speckit.infrastructure.repository import SpecKitRepository


class TestImmutability:
    def test_no_method_resyncs_snapshot_from_idea_or_task_ids(self):
        for name, method in inspect.getmembers(SpecKitRepository, predicate=inspect.isfunction):
            if name in ("create_context",):
                continue
            params = set(inspect.signature(method).parameters)
            assert not ({"idea_ids", "task_ids"} & params), f"{name} accepts idea_ids/task_ids: {params}"

    def test_export_content_has_no_update_method(self):
        for name, method in inspect.getmembers(SpecKitRepository, predicate=inspect.isfunction):
            if name.startswith("_") or name in ("create_export", "get_export_by_id", "get_export_by_context_id", "list_exports_for_project"):
                continue
            params = set(inspect.signature(method).parameters)
            assert "export_content" not in params, f"{name} accepts export_content: {params}"
