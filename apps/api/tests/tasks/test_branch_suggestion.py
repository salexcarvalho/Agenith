"""Feature 032 US2 — deterministic branch suggestions (T003)."""
import uuid

from agenith.tasks.domain.branch_name import branch_suggestion


class TestBranchSuggestion:
    def test_shape_and_determinism(self):
        task_id = uuid.UUID("12345678-abcd-4ef0-8123-456789abcdef")
        first = branch_suggestion(task_id, "Exportar relatório CSV")
        assert first == "feature/12345678-exportar-relatorio-csv"
        assert branch_suggestion(task_id, "Exportar relatório CSV") == first

    def test_slug_is_capped_at_40_chars(self):
        task_id = uuid.uuid4()
        long_title = "uma tarefa com um título absurdamente longo que nunca caberia num branch"
        suggestion = branch_suggestion(task_id, long_title)
        _, _, slug_part = suggestion.partition(f"feature/{task_id.hex[:8]}-")
        assert len(slug_part) <= 40
        assert not slug_part.endswith("-")

    def test_non_ascii_only_title_falls_back_to_ref(self):
        task_id = uuid.uuid4()
        assert branch_suggestion(task_id, "日本語のみ") == f"feature/{task_id.hex[:8]}"

    def test_special_characters_collapse_to_single_hyphens(self):
        task_id = uuid.uuid4()
        suggestion = branch_suggestion(task_id, "Fix:  the (weird)   spacing!!")
        assert suggestion.endswith("-fix-the-weird-spacing")


class TestBranchSuggestionInTaskDetail:
    def test_task_detail_exposes_branch_suggestion(self, client, sent_emails):
        from tests.tasks.conftest import setup_project_with_board

        _, _, _, board = setup_project_with_board(client, sent_emails, "branch-field")
        task = client.post(
            f"/boards/{board['id']}/tasks",
            json={"column_id": board["columns"][0]["id"], "title": "Exportar CSV"},
        ).json()

        detail = client.get(f"/tasks/{task['id']}").json()
        ref = task["id"].replace("-", "")[:8]
        assert detail["branch_suggestion"] == f"feature/{ref}-exportar-csv"
