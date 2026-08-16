"""Integration tests for the avatar upload/confirm/delete flow (feature 023).

Reuses tests/files/conftest.py's `fake_storage` fixture — the same in-memory StoragePort
fake feature 008's own upload tests use, never a real S3-compatible endpoint.
"""
from tests.tenancy_conftest_shared import register_and_login


class TestAvatarUpload:
    def test_upload_confirm_round_trip_sets_avatar_url(self, client, sent_emails, fake_storage):
        register_and_login(client, sent_emails, "avatar-a@example.com")

        upload = client.post(
            "/users/me/avatar/upload-url", json={"content_type": "image/png", "size_bytes": 1024}
        )
        assert upload.status_code == 201, upload.text
        upload_body = upload.json()
        assert upload_body["avatar_object_key"]

        confirm = client.post(
            "/users/me/avatar/confirm",
            json={"avatar_object_key": upload_body["avatar_object_key"], "content_type": "image/png"},
        )
        assert confirm.status_code == 200, confirm.text
        assert confirm.json()["avatar_url"]

        profile = client.get("/users/me").json()
        assert profile["avatar_url"]

    def test_disallowed_content_type_rejected(self, client, sent_emails, fake_storage):
        register_and_login(client, sent_emails, "avatar-b@example.com")

        resp = client.post(
            "/users/me/avatar/upload-url",
            json={"content_type": "application/pdf", "size_bytes": 1024},
        )
        assert resp.status_code == 422, resp.text
        assert resp.json()["detail"]["error"]["code"] == "content_type_not_allowed"

    def test_oversized_avatar_rejected(self, client, sent_emails, fake_storage):
        register_and_login(client, sent_emails, "avatar-c@example.com")

        resp = client.post(
            "/users/me/avatar/upload-url",
            json={"content_type": "image/png", "size_bytes": 999_999_999},
        )
        assert resp.status_code == 422, resp.text
        assert resp.json()["detail"]["error"]["code"] == "file_too_large"

    def test_replacing_avatar_deletes_the_previous_object(self, client, sent_emails, fake_storage):
        register_and_login(client, sent_emails, "avatar-d@example.com")

        first = client.post(
            "/users/me/avatar/upload-url", json={"content_type": "image/png", "size_bytes": 1024}
        ).json()
        client.post(
            "/users/me/avatar/confirm",
            json={"avatar_object_key": first["avatar_object_key"], "content_type": "image/png"},
        )

        second = client.post(
            "/users/me/avatar/upload-url", json={"content_type": "image/webp", "size_bytes": 2048}
        ).json()
        client.post(
            "/users/me/avatar/confirm",
            json={"avatar_object_key": second["avatar_object_key"], "content_type": "image/webp"},
        )

        assert first["avatar_object_key"] in fake_storage.deleted_keys

    def test_delete_avatar_clears_it_and_deletes_the_object(self, client, sent_emails, fake_storage):
        register_and_login(client, sent_emails, "avatar-e@example.com")

        upload = client.post(
            "/users/me/avatar/upload-url", json={"content_type": "image/png", "size_bytes": 1024}
        ).json()
        client.post(
            "/users/me/avatar/confirm",
            json={"avatar_object_key": upload["avatar_object_key"], "content_type": "image/png"},
        )

        resp = client.delete("/users/me/avatar")
        assert resp.status_code == 204, resp.text
        assert upload["avatar_object_key"] in fake_storage.deleted_keys

        profile = client.get("/users/me").json()
        assert profile["avatar_url"] is None
