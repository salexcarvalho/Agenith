"""Integration test: revoking an Idea author's Project membership retains the Idea's
history/authorship unchanged (feature 006, Polish: T042, FR-018)."""
from tests.ideas.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


class TestRevokedAuthorRetention:
    def test_idea_and_history_survive_author_revocation(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "x")

        author = new_client_for(client, sent_emails, "author-x@example.com")
        author_id = user_id_of(author)
        seed_project_membership(author_id, project["id"], "EDITOR")

        idea = author.post(
            f"/projects/{project['id']}/ideas", json={"title": "Authored idea"}
        ).json()
        author.post(f"/ideas/{idea['id']}/transition", json={"to_state": "PROPOSED"})
        author.post(f"/ideas/{idea['id']}/comments", json={"body": "my own note"})

        # PROJECT_MANAGER (client) revokes the author's membership.
        revoke_resp = client.post(f"/projects/{project['id']}/members/{author_id}/revoke")
        assert revoke_resp.status_code == 200, revoke_resp.text

        # Idea, authorship attribution, and history are all retained unchanged.
        read = client.get(f"/ideas/{idea['id']}")
        assert read.status_code == 200
        assert read.json()["created_by"] == str(author_id)

        activity = client.get(f"/ideas/{idea['id']}/activity").json()["events"]
        assert len(activity) == 3  # created, transition, comment
        assert any(e["type"] == "transition" and e["actor_user_id"] == str(author_id) for e in activity)

        # The revoked former member can no longer act on it.
        blocked = author.post(f"/ideas/{idea['id']}/comments", json={"body": "still here?"})
        assert blocked.status_code == 404

        # A remaining authorized member may continue moving it through its lifecycle.
        cont = client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "IN_REVIEW"})
        assert cont.status_code == 200, cont.text
