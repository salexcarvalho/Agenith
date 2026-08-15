"""Delete/retention tests (feature 008, US3: T033-T036)."""
from datetime import UTC, datetime, timedelta

from agenith.files.application.purge_expired import purge_expired
from agenith.files.infrastructure.repository import PURGE_RETENTION_WINDOW, FileRepository
from agenith.identity.api import dependencies as deps_module
from tests.files.conftest import FakeStoragePort, setup_project
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


def _upload_and_confirm(client, project_id: str, suffix: str = "x") -> dict:
    upload = client.post(
        f"/projects/{project_id}/files/upload-url",
        json={"filename": f"{suffix}.txt", "content_type": "text/plain", "size_bytes": 5},
    ).json()
    return client.post(f"/files/{upload['file_id']}/confirm-upload", json={}).json()


class TestDeleteRetention:
    def test_delete_immediately_hides_file(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "a")
        confirmed = _upload_and_confirm(client, project["id"])

        resp = client.delete(f"/files/{confirmed['id']}")
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "deleted"

        listing = client.get(f"/projects/{project['id']}/files").json()
        assert listing["files"] == []

        download = client.get(f"/files/{confirmed['id']}/download-url")
        assert download.status_code == 404

    def test_user_without_delete_capability_gets_403(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        confirmed = _upload_and_confirm(client, project["id"])

        viewer = new_client_for(client, sent_emails, "viewer-b@example.com")
        viewer_id = user_id_of(viewer)
        seed_project_membership(viewer_id, project["id"], "VIEWER")

        resp = viewer.delete(f"/files/{confirmed['id']}")
        assert resp.status_code == 403, resp.text

    def test_purge_eligible_only_past_retention_window(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "c")
        recent = _upload_and_confirm(client, project["id"], "recent")
        old = _upload_and_confirm(client, project["id"], "old")

        client.delete(f"/files/{recent['id']}")
        client.delete(f"/files/{old['id']}")

        db = deps_module._session_factory()
        try:
            repo = FileRepository(db)
            # Backdate `old`'s deleted_at past the retention window directly (repository-level,
            # bypassing the API — there is no time-travel via HTTP).
            import uuid as uuid_module

            from agenith.files.infrastructure.models import FileAttachmentModel

            model = db.query(FileAttachmentModel).filter_by(id=uuid_module.UUID(old["id"])).first()
            model.deleted_at = datetime.now(UTC) - PURGE_RETENTION_WINDOW - timedelta(days=1)
            db.commit()

            eligible = repo.list_purge_eligible()
            eligible_ids = {str(f.id) for f in eligible}
            assert old["id"] in eligible_ids
            assert recent["id"] not in eligible_ids
        finally:
            db.close()

    def test_purge_expired_deletes_from_storage_and_marks_purged(self, client, sent_emails, fake_storage):
        _org, _ws, project = setup_project(client, sent_emails, "d")
        confirmed = _upload_and_confirm(client, project["id"])
        client.delete(f"/files/{confirmed['id']}")

        db = deps_module._session_factory()
        try:
            import uuid as uuid_module

            from agenith.files.infrastructure.models import FileAttachmentModel

            model = db.query(FileAttachmentModel).filter_by(id=uuid_module.UUID(confirmed["id"])).first()
            model.deleted_at = datetime.now(UTC) - PURGE_RETENTION_WINDOW - timedelta(days=1)
            db.commit()

            fake = FakeStoragePort()
            purged_count = purge_expired(db=db, storage=fake)
            db.commit()

            assert purged_count == 1
            repo = FileRepository(db)
            refreshed = repo.get_by_id(uuid_module.UUID(confirmed["id"]))
            assert refreshed.purged_at is not None
            assert len(fake.deleted_keys) == 1
        finally:
            db.close()
