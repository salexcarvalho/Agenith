"""Integration tests for WIP-limit enforcement on Task movement (feature 007, US3: T036/T038)."""
import threading
import uuid

from tests.tasks.conftest import setup_project_with_board


def _set_wip_limit(client, board, column_id, limit):
    resp = client.patch(
        f"/boards/{board['id']}/columns",
        json={"columns": [{"id": column_id, "name": "Limited", "wip_limit": limit}]},
    )
    assert resp.status_code == 200, resp.text


class TestWipLimit:
    def test_move_into_at_capacity_column_rejected(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "a")
        backlog_id = board["columns"][0]["id"]
        limited_id = board["columns"][1]["id"]
        _set_wip_limit(client, board, limited_id, 1)

        client.post(f"/boards/{board['id']}/tasks", json={"column_id": limited_id, "title": "Occupant"})
        mover = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": backlog_id, "title": "Mover"}
        ).json()

        resp = client.post(
            f"/tasks/{mover['id']}/move", json={"column_id": limited_id, "position": "z"}
        )
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "wip_limit_exceeded"
        assert resp.json()["detail"]["error"]["limit"] == 1

    def test_lowering_wip_limit_below_current_count_does_not_force_correction(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "b")
        column_id = board["columns"][0]["id"]
        client.post(f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "One"})
        client.post(f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Two"})

        # Lower the WIP limit below the current count of 2 — existing Tasks are unaffected
        # (proven via the delete-block: both Tasks are still there, none silently removed).
        _set_wip_limit(client, board, column_id, 1)

        resp = client.delete(f"/boards/{board['id']}/columns/{column_id}")
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["task_count"] == 2

    def test_two_simultaneous_moves_into_limit_one_column_exactly_one_succeeds(
        self, client, sent_emails
    ):
        """Real concurrency (FR-008 atomicity, T036): two threads, two DB sessions, racing to
        move distinct Tasks into the same limit-1 Column. The target Column's `SELECT ...
        FOR UPDATE` row lock (`TaskRepository.move_task`) serializes the two transactions —
        exactly one must succeed, the other must see `WipLimitExceeded` after recounting.
        """
        from agenith.identity.api import dependencies as deps_module
        from agenith.tasks.domain.errors import WipLimitExceeded
        from agenith.tasks.infrastructure.repository import TaskRepository

        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "c")
        backlog_id = board["columns"][0]["id"]
        limited_id = board["columns"][1]["id"]
        _set_wip_limit(client, board, limited_id, 1)

        task_a = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": backlog_id, "title": "A"}
        ).json()
        task_b = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": backlog_id, "title": "B"}
        ).json()
        actor_id = uuid.UUID(task_a["reporter_id"])

        results: dict[str, object] = {}
        barrier = threading.Barrier(2)

        def _attempt_move(key, task):
            db = deps_module._session_factory()
            try:
                repo = TaskRepository(db)
                barrier.wait()
                try:
                    repo.move_task(
                        task_id=uuid.UUID(task["id"]),
                        actor_user_id=actor_id,
                        expected_column_id=uuid.UUID(backlog_id),
                        expected_position=task["position"],
                        new_column_id=uuid.UUID(limited_id),
                        new_position="m",
                    )
                    db.commit()
                    results[key] = "succeeded"
                except WipLimitExceeded:
                    db.rollback()
                    results[key] = "rejected"
            finally:
                db.close()

        t1 = threading.Thread(target=_attempt_move, args=("a", task_a))
        t2 = threading.Thread(target=_attempt_move, args=("b", task_b))
        t1.start()
        t2.start()
        t1.join(timeout=10)
        t2.join(timeout=10)

        outcomes = list(results.values())
        assert outcomes.count("succeeded") == 1, outcomes
        assert outcomes.count("rejected") == 1, outcomes
