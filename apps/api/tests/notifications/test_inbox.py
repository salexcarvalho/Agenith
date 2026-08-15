from tests.notifications.conftest import new_client_for, setup_project, user_id_of


class TestInbox:
    def test_mark_read_sets_read_and_read_at(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "inbox")
        invitee = new_client_for(client, sent_emails, "notif-inbox-invitee@example.com")
        client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(user_id_of(invitee)), "suggested_role": "MEMBER"},
        )
        notification = client.get("/notifications").json()[0]

        resp = client.post(f"/notifications/{notification['id']}/read")
        assert resp.status_code == 200
        body = resp.json()
        assert body["read"] is True
        assert body["read_at"] is not None

        refetched = next(n for n in client.get("/notifications").json() if n["id"] == notification["id"])
        assert refetched["read"] is True

    def test_unread_only_filter(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "inbox-filter")
        invitee = new_client_for(client, sent_emails, "notif-filter-invitee@example.com")
        client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(user_id_of(invitee)), "suggested_role": "MEMBER"},
        )
        notification = client.get("/notifications").json()[0]
        client.post(f"/notifications/{notification['id']}/read")

        unread = client.get("/notifications", params={"unread_only": True}).json()
        assert notification["id"] not in [n["id"] for n in unread]
