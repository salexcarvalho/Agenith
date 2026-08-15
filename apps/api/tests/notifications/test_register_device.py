from tests.notifications.conftest import register_and_login


class TestRegisterDevice:
    def test_registration_creates_active_device(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-device-a@example.com")

        resp = client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-a"})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["status"] == "active"
        assert body["platform"] == "ios"
        assert body["push_token"] == "tok-a"

    def test_reregistering_same_token_refreshes_rather_than_duplicates(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-device-b@example.com")

        first = client.post("/notifications/devices", json={"platform": "android", "push_token": "tok-b"}).json()
        client.delete(f"/notifications/devices/{first['id']}")

        second = client.post("/notifications/devices", json={"platform": "android", "push_token": "tok-b"}).json()
        assert second["id"] == first["id"]
        assert second["status"] == "active"

    def test_two_devices_for_same_user_tracked_independently(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-device-c@example.com")

        d1 = client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-c1"}).json()
        d2 = client.post("/notifications/devices", json={"platform": "android", "push_token": "tok-c2"}).json()

        assert d1["id"] != d2["id"]
        client.delete(f"/notifications/devices/{d1['id']}")

        # d2 remains active — independent revocation.
        third = client.post("/notifications/devices", json={"platform": "android", "push_token": "tok-c2"}).json()
        assert third["id"] == d2["id"]
        assert third["status"] == "active"

    def test_invalid_platform_rejected(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-device-d@example.com")
        resp = client.post("/notifications/devices", json={"platform": "windows", "push_token": "tok-d"})
        assert resp.status_code == 422
