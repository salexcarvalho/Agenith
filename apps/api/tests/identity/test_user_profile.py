"""Integration tests for GET/PUT /users/me (feature 023)."""
from tests.tenancy_conftest_shared import register_and_login


class TestGetProfile:
    def test_get_profile_returns_defaults_when_no_row_exists(self, client, sent_emails):
        register_and_login(client, sent_emails, "profile-get1@example.com")

        resp = client.get("/users/me")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["email"] == "profile-get1@example.com"
        assert body["display_name"] is None
        assert body["avatar_url"] is None

    def test_get_profile_requires_authentication(self, client):
        resp = client.get("/users/me")
        assert resp.status_code == 401


class TestUpdateProfile:
    def test_put_display_name_persists(self, client, sent_emails):
        register_and_login(client, sent_emails, "profile-put1@example.com")

        resp = client.put("/users/me", json={"display_name": "Ada Lovelace"})
        assert resp.status_code == 200, resp.text
        assert resp.json()["display_name"] == "Ada Lovelace"

        get_resp = client.get("/users/me")
        assert get_resp.json()["display_name"] == "Ada Lovelace"

    def test_put_empty_display_name_rejected(self, client, sent_emails):
        register_and_login(client, sent_emails, "profile-put2@example.com")

        resp = client.put("/users/me", json={"display_name": "   "})
        assert resp.status_code == 422, resp.text
        assert resp.json()["detail"]["error"]["code"] == "invalid_display_name"

    def test_put_null_display_name_clears_it(self, client, sent_emails):
        register_and_login(client, sent_emails, "profile-put3@example.com")
        client.put("/users/me", json={"display_name": "Grace Hopper"})

        resp = client.put("/users/me", json={"display_name": None})
        assert resp.status_code == 200, resp.text
        assert resp.json()["display_name"] is None
