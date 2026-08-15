"""Integration tests for Task comments (feature 007, US4: T042)."""
from tests.tasks.conftest import (
    new_client_for,
    seed_project_membership,
    setup_project_with_board,
    user_id_of,
)


class TestComments:
    def test_add_comment_visible_to_other_members(self, client, sent_emails):
        _org, _ws, project, board = setup_project_with_board(client, sent_emails, "a")
        column_id = board["columns"][0]["id"]
        task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Discuss me"}
        ).json()

        other = new_client_for(client, sent_emails, "other-a@example.com")
        other_id = user_id_of(other)
        seed_project_membership(other_id, project["id"], "VIEWER")

        resp = client.post(f"/tasks/{task['id']}/comments", json={"body": "First comment"})
        assert resp.status_code == 201, resp.text

        seen = other.get(f"/tasks/{task['id']}/activity").json()["events"]
        assert any(e["type"] == "comment" and e["data"]["body"] == "First comment" for e in seen)

    def test_edit_delete_own_comment_and_others_403(self, client, sent_emails):
        _org, _ws, project, board = setup_project_with_board(client, sent_emails, "b")
        column_id = board["columns"][0]["id"]
        task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "T"}
        ).json()

        author = new_client_for(client, sent_emails, "author-b@example.com")
        author_id = user_id_of(author)
        seed_project_membership(author_id, project["id"], "EDITOR")
        comment = author.post(f"/tasks/{task['id']}/comments", json={"body": "mine"}).json()

        edit_by_other = client.patch(
            f"/tasks/{task['id']}/comments/{comment['id']}", json={"body": "hijack"}
        )
        assert edit_by_other.status_code == 403, edit_by_other.text

        edit_by_author = author.patch(
            f"/tasks/{task['id']}/comments/{comment['id']}", json={"body": "edited"}
        )
        assert edit_by_author.status_code == 200, edit_by_author.text
        assert edit_by_author.json()["edited_at"] is not None

        delete_by_other = client.delete(f"/tasks/{task['id']}/comments/{comment['id']}")
        assert delete_by_other.status_code == 403, delete_by_other.text

        delete_by_author = author.delete(f"/tasks/{task['id']}/comments/{comment['id']}")
        assert delete_by_author.status_code == 200, delete_by_author.text

    def test_comment_allowed_regardless_of_task_state(self, client, sent_emails):
        """Edge Cases: comments are never blocked by any Task state (Tasks have no terminal
        lifecycle state in this feature, unlike 006's Ideas — this proves comments work
        immediately after creation, on any Task)."""
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "c")
        column_id = board["columns"][0]["id"]
        task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "T"}
        ).json()

        resp = client.post(f"/tasks/{task['id']}/comments", json={"body": "still commentable"})
        assert resp.status_code == 201, resp.text
