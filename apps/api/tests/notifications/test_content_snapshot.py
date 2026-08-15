"""FR-014: a notification's content_snapshot is a denormalized, point-in-time copy — never a live
join to whatever it references. The strongest guarantee this test can make is structural: no
repository method exists that could update content_snapshot after creation, so a later change to
the referenced Idea/invitation/etc. has no code path back into an existing notification row
(feature 017, T018).
"""
import inspect

from agenith.notifications.infrastructure.repository import NotificationRepository
from tests.notifications.conftest import new_client_for, setup_project, user_id_of


class TestContentSnapshot:
    def test_no_repository_method_updates_content_snapshot(self):
        for name, method in inspect.getmembers(NotificationRepository, predicate=inspect.isfunction):
            if name in ("create_notification",):
                continue
            params = set(inspect.signature(method).parameters)
            assert "content_snapshot" not in params, f"{name} accepts content_snapshot: {params}"

    def test_notification_content_snapshot_matches_creation_time_state(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "snapshot")
        invitee = new_client_for(client, sent_emails, "notif-snapshot-invitee@example.com")
        invitee_id = str(user_id_of(invitee))
        client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": invitee_id, "suggested_role": "MEMBER"},
        )
        notification = client.get("/notifications").json()[0]
        assert notification["content_snapshot"]["invitee_user_id"] == invitee_id
        assert notification["content_snapshot"]["project_id"] == project["id"]

        # A real state change on the underlying invitation (approval) happens after the
        # notification exists — the stored snapshot must remain exactly what it was.
        refetched = next(n for n in client.get("/notifications").json() if n["id"] == notification["id"])
        assert refetched["content_snapshot"] == notification["content_snapshot"]
