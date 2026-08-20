"""Feature 035 — bulk board dependency edges (T003)."""
from tests.tasks.conftest import setup_project_with_board


def _task(client, board, title):
    return client.post(
        f"/boards/{board['id']}/tasks",
        json={"column_id": board["columns"][0]["id"], "title": title},
    ).json()


class TestBoardDependencies:
    def test_returns_exactly_the_boards_edges(self, client, sent_emails):
        _, _, project, board = setup_project_with_board(client, sent_emails, "bdep-exact")
        a = _task(client, board, "A")
        b = _task(client, board, "B")
        c = _task(client, board, "C")
        assert client.post(
            f"/tasks/{a['id']}/dependencies", json={"blocked_task_id": b["id"]}
        ).status_code == 201
        assert client.post(
            f"/tasks/{b['id']}/dependencies", json={"blocked_task_id": c["id"]}
        ).status_code == 201

        # edge in another board of the same project must not leak in
        other_board = client.post(f"/projects/{project['id']}/boards", json={"name": "Other"}).json()
        x = _task(client, other_board, "X")
        y = _task(client, other_board, "Y")
        assert client.post(
            f"/tasks/{x['id']}/dependencies", json={"blocked_task_id": y["id"]}
        ).status_code == 201

        resp = client.get(f"/boards/{board['id']}/dependencies")
        assert resp.status_code == 200, resp.text
        edges = {(e["blocking_task_id"], e["blocked_task_id"]) for e in resp.json()["edges"]}
        assert edges == {(a["id"], b["id"]), (b["id"], c["id"])}

    def test_empty_board_returns_no_edges(self, client, sent_emails):
        _, _, _, board = setup_project_with_board(client, sent_emails, "bdep-empty")
        resp = client.get(f"/boards/{board['id']}/dependencies")
        assert resp.status_code == 200
        assert resp.json()["edges"] == []

    def test_non_member_gets_404(self, client, sent_emails):
        from tests.tenancy_conftest_shared import new_client_for

        _, _, _, board = setup_project_with_board(client, sent_emails, "bdep-authz")
        outsider = new_client_for(client, sent_emails, "bdep-outsider@example.com")
        assert outsider.get(f"/boards/{board['id']}/dependencies").status_code == 404
