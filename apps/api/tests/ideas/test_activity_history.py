"""Integration tests for merged Idea activity history (feature 006, US3: T032-T034)."""
from tests.ideas.conftest import setup_project


def _create_idea(client, project_id, title="Timeline idea"):
    return client.post(f"/projects/{project_id}/ideas", json={"title": title}).json()


class TestActivityHistory:
    def test_fresh_idea_has_exactly_one_created_entry(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "t")
        idea = _create_idea(client, project["id"])

        resp = client.get(f"/ideas/{idea['id']}/activity")
        assert resp.status_code == 200, resp.text
        events = resp.json()["events"]
        assert len(events) == 1
        assert events[0]["type"] == "created"

    def test_comments_and_transitions_merge_in_chronological_order(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "u")
        idea = _create_idea(client, project["id"])

        client.post(f"/ideas/{idea['id']}/comments", json={"body": "first"})
        client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "PROPOSED"})
        client.post(f"/ideas/{idea['id']}/comments", json={"body": "second"})

        events = client.get(f"/ideas/{idea['id']}/activity").json()["events"]
        types = [e["type"] for e in events]
        assert types == ["created", "comment", "transition", "comment"]
        timestamps = [e["timestamp"] for e in events]
        assert timestamps == sorted(timestamps)

    def test_deleting_comment_retains_it_in_history_marked_deleted(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "v")
        idea = _create_idea(client, project["id"])
        comment = client.post(f"/ideas/{idea['id']}/comments", json={"body": "temp"}).json()
        client.delete(f"/ideas/{idea['id']}/comments/{comment['id']}")

        events = client.get(f"/ideas/{idea['id']}/activity").json()["events"]
        comment_events = [e for e in events if e["type"] == "comment"]
        assert len(comment_events) == 1
        assert comment_events[0]["data"]["deleted_at"] is not None
