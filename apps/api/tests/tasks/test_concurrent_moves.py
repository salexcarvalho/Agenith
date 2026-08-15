"""Integration test for concurrent conflicting Task-movement conflict (feature 007, US3:
T025/T037, FR-009/SC-003).

Mirrors 006's `test_concurrent_transitions.py` pattern: two independent DB sessions race
to move the same Task; the first commits, the second's conditional UPDATE (still
targeting the Task's original column/position) must affect zero rows and be detected as
a stale-position conflict — the exact FR-009 mechanism, not just a logical re-check.
"""
import uuid

from tests.tasks.conftest import setup_project_with_board


class TestConcurrentMoves:
    def test_exactly_one_of_two_concurrent_moves_succeeds(self, client, sent_emails):
        from agenith.identity.api import dependencies as deps_module
        from agenith.tasks.domain.errors import StalePosition
        from agenith.tasks.infrastructure.repository import TaskRepository

        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "a")
        backlog_id = uuid.UUID(board["columns"][0]["id"])
        todo_id = uuid.UUID(board["columns"][1]["id"])
        review_id = uuid.UUID(board["columns"][2]["id"])

        task = client.post(
            f"/boards/{board['id']}/tasks",
            json={"column_id": str(backlog_id), "title": "Race task"},
        ).json()
        task_id = uuid.UUID(task["id"])
        original_position = task["position"]

        db_a = deps_module._session_factory()
        db_b = deps_module._session_factory()
        try:
            repo_a = TaskRepository(db_a)
            repo_b = TaskRepository(db_b)

            # Both "read" the Task while it is still in the Backlog column (racing clients).
            assert repo_a.get_task_by_id(task_id).column_id == backlog_id
            assert repo_b.get_task_by_id(task_id).column_id == backlog_id

            winner_actor = uuid.UUID(task["reporter_id"])
            winner = repo_a.move_task(
                task_id=task_id,
                actor_user_id=winner_actor,
                expected_column_id=backlog_id,
                expected_position=original_position,
                new_column_id=todo_id,
                new_position="m",
            )
            db_a.commit()
            assert winner.column_id == todo_id

            raised = False
            try:
                repo_b.move_task(
                    task_id=task_id,
                    actor_user_id=winner_actor,
                    expected_column_id=backlog_id,
                    expected_position=original_position,
                    new_column_id=review_id,
                    new_position="m",
                )
            except StalePosition:
                raised = True
            db_b.rollback()
            assert raised, "losing concurrent move must be rejected as stale, not silently applied"

            final = repo_a.get_task_by_id(task_id)
            assert final.column_id == todo_id
        finally:
            db_a.close()
            db_b.close()
