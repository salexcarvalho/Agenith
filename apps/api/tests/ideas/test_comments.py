"""Integration tests for Idea comments (feature 006, US3: T029-T031)."""
from tests.ideas.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


def _create_idea(client, project_id, title="Discuss me"):
    return client.post(f"/projects/{project_id}/ideas", json={"title": title}).json()


class TestComments:
    def test_add_comment_visible_to_other_members(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "o")
        idea = _create_idea(client, project["id"])

        resp = client.post(f"/ideas/{idea['id']}/comments", json={"body": "First thought"})
        assert resp.status_code == 201, resp.text
        assert resp.json()["body"] == "First thought"

        member = new_client_for(client, sent_emails, "member-o@example.com")
        member_id = user_id_of(member)
        seed_project_membership(member_id, project["id"], "MEMBER")

        listing = member.get(f"/ideas/{idea['id']}/activity")
        assert listing.status_code == 200
        comments = [e for e in listing.json()["events"] if e["type"] == "comment"]
        assert len(comments) == 1

    def test_edit_own_comment_sets_edited_at(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "p")
        idea = _create_idea(client, project["id"])
        comment = client.post(f"/ideas/{idea['id']}/comments", json={"body": "typo"}).json()

        resp = client.patch(
            f"/ideas/{idea['id']}/comments/{comment['id']}", json={"body": "fixed"}
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["body"] == "fixed"
        assert body["edited_at"] is not None

    def test_other_users_edit_attempt_forbidden(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "q")
        idea = _create_idea(client, project["id"])
        comment = client.post(f"/ideas/{idea['id']}/comments", json={"body": "mine"}).json()

        other = new_client_for(client, sent_emails, "other-q@example.com")
        other_id = user_id_of(other)
        seed_project_membership(other_id, project["id"], "MEMBER")

        resp = other.patch(f"/ideas/{idea['id']}/comments/{comment['id']}", json={"body": "hijack"})
        assert resp.status_code == 403, resp.text

    def test_delete_own_comment_sets_deleted_at(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "r")
        idea = _create_idea(client, project["id"])
        comment = client.post(f"/ideas/{idea['id']}/comments", json={"body": "temp"}).json()

        resp = client.delete(f"/ideas/{idea['id']}/comments/{comment['id']}")
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "deleted"

    def test_comment_allowed_on_terminal_state_idea(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "s")
        idea = _create_idea(client, project["id"])
        client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "ARCHIVED"})

        resp = client.post(f"/ideas/{idea['id']}/comments", json={"body": "still discussing"})
        assert resp.status_code == 201, resp.text
