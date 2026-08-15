"""Integration tests for the download flow (feature 008, US2: T027, T029)."""
from tests.files.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


def _upload_and_confirm(client, project_id: str, suffix: str = "x") -> dict:
    upload = client.post(
        f"/projects/{project_id}/files/upload-url",
        json={"filename": f"{suffix}.txt", "content_type": "text/plain", "size_bytes": 5},
    ).json()
    return client.post(f"/files/{upload['file_id']}/confirm-upload", json={}).json()


class TestRequestDownload:
    def test_authorized_member_gets_fresh_presigned_url(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "a")
        confirmed = _upload_and_confirm(client, project["id"])

        resp = client.get(f"/files/{confirmed['id']}/download-url")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["download_url"].startswith("https://fake-object-store.example/download/")
        assert body["expires_in"] == 300

    def test_revoked_member_denied_on_next_request(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        confirmed = _upload_and_confirm(client, project["id"])

        member = new_client_for(client, sent_emails, "member-b@example.com")
        member_id = user_id_of(member)
        seed_project_membership(member_id, project["id"], "VIEWER")

        ok = member.get(f"/files/{confirmed['id']}/download-url")
        assert ok.status_code == 200, ok.text

        revoke = client.post(f"/projects/{project['id']}/members/{member_id}/revoke")
        assert revoke.status_code == 200, revoke.text

        blocked = member.get(f"/files/{confirmed['id']}/download-url")
        assert blocked.status_code == 404, blocked.text
