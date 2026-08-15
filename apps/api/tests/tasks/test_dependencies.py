"""Integration tests for Task dependencies (feature 007, US4: T043/T044)."""
from tests.tasks.conftest import setup_project_with_board


def _create_task(client, board, title):
    column_id = board["columns"][0]["id"]
    return client.post(f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": title}).json()


class TestDependencies:
    def test_declare_valid_dependency_visible_on_both_tasks(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "a")
        task_a = _create_task(client, board, "A")
        task_b = _create_task(client, board, "B")

        resp = client.post(
            f"/tasks/{task_a['id']}/dependencies", json={"blocked_task_id": task_b["id"]}
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["blocking_task_id"] == task_a["id"]
        assert body["blocked_task_id"] == task_b["id"]

        activity_a = client.get(f"/tasks/{task_a['id']}/activity").json()["events"]
        activity_b = client.get(f"/tasks/{task_b['id']}/activity").json()["events"]
        assert any(e["type"] == "dependency" for e in activity_a)
        assert any(e["type"] == "dependency" for e in activity_b)

    def test_direct_two_task_cycle_rejected(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "b")
        task_a = _create_task(client, board, "A")
        task_b = _create_task(client, board, "B")

        client.post(f"/tasks/{task_a['id']}/dependencies", json={"blocked_task_id": task_b["id"]})
        resp = client.post(f"/tasks/{task_b['id']}/dependencies", json={"blocked_task_id": task_a["id"]})
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "dependency_cycle"

    def test_longer_n_node_cycle_rejected(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "c")
        task_a = _create_task(client, board, "A")
        task_b = _create_task(client, board, "B")
        task_c = _create_task(client, board, "C")

        client.post(f"/tasks/{task_a['id']}/dependencies", json={"blocked_task_id": task_b["id"]})
        client.post(f"/tasks/{task_b['id']}/dependencies", json={"blocked_task_id": task_c["id"]})

        resp = client.post(f"/tasks/{task_c['id']}/dependencies", json={"blocked_task_id": task_a["id"]})
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "dependency_cycle"
