"""Credential non-exposure test (feature 008, US2: T030, SC-003).

Scans actual response bodies (success and error) for RUSTFS credential values — not a
code-review check, a runtime assertion against real HTTP responses.
"""
import os

from tests.files.conftest import setup_project


class TestCredentialNonExposure:
    def test_no_response_ever_contains_rustfs_credentials(self, client, sent_emails, fake_storage):
        secret_markers = [
            os.environ.get("RUSTFS_ACCESS_KEY", "test"),
            os.environ.get("RUSTFS_SECRET_KEY", "test"),
        ]

        _org, _ws, project = setup_project(client, sent_emails, "a")

        responses = []
        responses.append(
            client.post(
                f"/projects/{project['id']}/files/upload-url",
                json={"filename": "x.txt", "content_type": "text/plain", "size_bytes": 1},
            )
        )
        file_id = responses[-1].json()["file_id"]
        responses.append(client.post(f"/files/{file_id}/confirm-upload", json={}))
        responses.append(client.get(f"/projects/{project['id']}/files"))
        responses.append(client.get(f"/files/{file_id}/download-url"))
        responses.append(
            client.post(
                f"/projects/{project['id']}/files/upload-url",
                json={"filename": "bad.exe", "content_type": "application/x-msdownload", "size_bytes": 1},
            )
        )
        responses.append(client.delete(f"/files/{file_id}"))

        for resp in responses:
            body_text = resp.text
            for marker in secret_markers:
                if marker:
                    assert marker not in body_text, f"credential leaked in response: {resp.request.url}"
