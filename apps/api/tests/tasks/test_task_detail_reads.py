def _create_task(client, board, title: str):
    return client.post(
        f"/boards/{board['id']}/tasks",
        json={"column_id": board["columns"][0]["id"], "title": title},
    ).json()


class TestTaskDetailReads:
    def test_lists_checklist_comments_and_dependencies(
        self, client, sent_emails
    ):
        _, _, _, board = setup_project_with_board(client, sent_emails, "detail-reads")
        first = _create_task(client, board, "First")
        second = _create_task(client, board, "Second")

        assert client.post(f"/tasks/{first['id']}/checklist", json={"text": "Verify"}).status_code == 201
        assert client.post(f"/tasks/{first['id']}/comments", json={"body": "Context"}).status_code == 201
        assert client.post(
            f"/tasks/{first['id']}/dependencies", json={"blocked_task_id": second["id"]}
        ).status_code == 201

        checklist = client.get(f"/tasks/{first['id']}/checklist")
        comments = client.get(f"/tasks/{first['id']}/comments")
        dependencies = client.get(f"/tasks/{first['id']}/dependencies")

        assert checklist.status_code == 200
        assert checklist.json()["items"][0]["text"] == "Verify"
        assert comments.status_code == 200
        assert comments.json()["comments"][0]["body"] == "Context"
        assert dependencies.status_code == 200
        assert dependencies.json()["dependencies"][0]["blocked_task_id"] == second["id"]

    def test_non_member_gets_non_enumerating_not_found(
        self, client, sent_emails
    ):
        _, _, _, board = setup_project_with_board(client, sent_emails, "detail-denied")
        task = _create_task(client, board, "Private")
        outsider = new_client_for(client, sent_emails, "detail-outsider@example.com")
        for suffix in ("checklist", "comments", "dependencies"):
            response = outsider.get(f"/tasks/{task['id']}/{suffix}")
            assert response.status_code == 404
            assert response.json()["detail"]["error"]["code"] == "not_found"
from tests.tasks.conftest import new_client_for, setup_project_with_board

