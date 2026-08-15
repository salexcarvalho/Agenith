"""Integration tests for the upload flow (feature 008, US1: T018-T021, T023)."""
from tests.files.conftest import setup_project


class TestRequestUpload:
    def test_request_upload_creates_pending_file(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        resp = client.post(
            f"/projects/{project['id']}/files/upload-url",
            json={"filename": "report.pdf", "content_type": "application/pdf", "size_bytes": 1024},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["file_id"]
        assert body["upload_url"].startswith("https://fake-object-store.example/upload/")
        assert body["expires_in"] == 300

        # Pending (unconfirmed) upload does not appear in the listing (Edge Cases, T023).
        listing = client.get(f"/projects/{project['id']}/files").json()
        assert listing["files"] == []

    def test_confirm_upload_marks_confirmed_and_lists(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        upload = client.post(
            f"/projects/{project['id']}/files/upload-url",
            json={"filename": "notes.txt", "content_type": "text/plain", "size_bytes": 42},
        ).json()

        resp = client.post(f"/files/{upload['file_id']}/confirm-upload", json={})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["id"] == upload["file_id"]
        assert body["original_filename"] == "notes.txt"

        listing = client.get(f"/projects/{project['id']}/files").json()
        assert len(listing["files"]) == 1
        assert listing["files"][0]["id"] == upload["file_id"]

    def test_oversized_upload_rejected_before_url_issuance(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "c")
        resp = client.post(
            f"/projects/{project['id']}/files/upload-url",
            json={"filename": "huge.bin", "content_type": "application/pdf", "size_bytes": 999_999_999},
        )
        assert resp.status_code == 422, resp.text
        assert resp.json()["detail"]["error"]["code"] == "file_too_large"

        listing = client.get(f"/projects/{project['id']}/files").json()
        assert listing["files"] == []

    def test_disallowed_content_type_rejected(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "d")
        resp = client.post(
            f"/projects/{project['id']}/files/upload-url",
            json={"filename": "virus.exe", "content_type": "application/x-msdownload", "size_bytes": 10},
        )
        assert resp.status_code == 422, resp.text
        assert resp.json()["detail"]["error"]["code"] == "content_type_not_allowed"

    def test_unsafe_filename_sanitized_but_original_preserved(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "e")
        upload = client.post(
            f"/projects/{project['id']}/files/upload-url",
            json={
                "filename": "../../etc/passwd.txt",
                "content_type": "text/plain",
                "size_bytes": 10,
            },
        ).json()
        assert "../" not in upload["upload_url"]

        confirmed = client.post(f"/files/{upload['file_id']}/confirm-upload", json={}).json()
        assert confirmed["original_filename"] == "../../etc/passwd.txt"
