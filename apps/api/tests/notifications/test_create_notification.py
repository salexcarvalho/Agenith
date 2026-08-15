from tests.notifications.conftest import new_client_for, setup_project, user_id_of


class TestCreateNotification:
    def test_invitation_proposal_creates_unread_notification_for_pm(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "create")
        invitee = new_client_for(client, sent_emails, "notif-invitee@example.com")

        client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(user_id_of(invitee)), "suggested_role": "MEMBER"},
        )

        notifications = client.get("/notifications").json()
        matching = [n for n in notifications if n["event_type"] == "invitation_pending_approval"]
        assert len(matching) == 1
        assert matching[0]["read"] is False
