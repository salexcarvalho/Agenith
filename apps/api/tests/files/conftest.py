from collections.abc import Iterator

import pytest

from agenith.storage.dependencies import get_storage_port
from tests.tenancy_conftest_shared import (  # noqa: F401
    _clean_tenancy_tables,
    client,
    db_engine,
    register_and_login,
    sent_emails,
    sent_pushes,
)


class FakeStoragePort:
    """In-memory StoragePort fake for tests — never hits a real S3-compatible endpoint."""

    def __init__(self) -> None:
        self.deleted_keys: list[str] = []

    def ping(self) -> bool:
        return True

    def presigned_upload_url(self, key: str, content_type: str, max_size_bytes: int) -> str:
        return f"https://fake-object-store.example/upload/{key}?content_type={content_type}"

    def presigned_download_url(self, key: str) -> str:
        return f"https://fake-object-store.example/download/{key}"

    def delete(self, key: str) -> None:
        self.deleted_keys.append(key)


@pytest.fixture()
def fake_storage(client) -> Iterator[FakeStoragePort]:  # noqa: F811 — pytest fixture-parameter shadowing
    fake = FakeStoragePort()
    client.app.dependency_overrides[get_storage_port] = lambda: fake
    yield fake
    client.app.dependency_overrides.pop(get_storage_port, None)


def setup_project(test_client, test_sent_emails, suffix: str):
    """Register+login the primary client, create Org/Workspace/Project (creator=PROJECT_MANAGER)."""
    register_and_login(test_client, test_sent_emails, f"files-{suffix}@example.com")
    org = test_client.post("/organizations", json={"name": f"FilesCo-{suffix}"}).json()
    ws = test_client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = test_client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project
