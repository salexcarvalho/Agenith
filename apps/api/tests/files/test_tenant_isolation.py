"""Tenant-isolation negative-path tests (feature 008: T022, T028, T035[part])."""
from tests.files.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for


class TestTenantIsolation:
    def test_non_member_upload_request_returns_404(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "a")
        outsider = new_client_for(client, sent_emails, "outsider-a@example.com")

        resp = outsider.post(
            f"/projects/{project['id']}/files/upload-url",
            json={"filename": "x.txt", "content_type": "text/plain", "size_bytes": 1},
        )
        assert resp.status_code == 404, resp.text

    def test_non_member_download_url_request_returns_404(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        upload = client.post(
            f"/projects/{project['id']}/files/upload-url",
            json={"filename": "x.txt", "content_type": "text/plain", "size_bytes": 1},
        ).json()
        client.post(f"/files/{upload['file_id']}/confirm-upload", json={})

        outsider = new_client_for(client, sent_emails, "outsider-b@example.com")
        resp = outsider.get(f"/files/{upload['file_id']}/download-url")
        assert resp.status_code == 404, resp.text
