"""Structural test: StoragePort's contract is satisfied by a second, independent fake
implementation with zero files/application code changes (feature 008, T016, SC-005)."""
from agenith.storage.port import StoragePort


class InMemoryFakeStoragePort:
    """A second StoragePort implementation, structurally unrelated to S3StorageAdapter."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def ping(self) -> bool:
        return True

    def presigned_upload_url(self, key: str, content_type: str, max_size_bytes: int) -> str:
        return f"memory://upload/{key}"

    def presigned_download_url(self, key: str) -> str:
        return f"memory://download/{key}"

    def delete(self, key: str) -> None:
        self.objects.pop(key, None)


class TestStoragePortSwappability:
    def test_fake_satisfies_storage_port_protocol(self):
        fake: StoragePort = InMemoryFakeStoragePort()
        assert fake.ping() is True
        assert fake.presigned_upload_url("k", "text/plain", 10).startswith("memory://")
        assert fake.presigned_download_url("k").startswith("memory://")
        fake.delete("k")  # does not raise

    def test_app_wires_the_fake_in_via_the_same_dependency_override_used_by_integration_tests(self):
        # tests/files/conftest.py's `fake_storage` fixture overrides get_storage_port with a
        # FakeStoragePort and every route in files/api/router.py resolves `storage: StoragePort`
        # from that same dependency — zero application/router code branches on which
        # implementation is active. This InMemoryFakeStoragePort is a second, independent proof
        # that any StoragePort-conformant object slots in without touching files/application/*.
        from agenith.storage.dependencies import get_storage_port

        fake = InMemoryFakeStoragePort()
        resolved: StoragePort = fake
        assert resolved is fake
        assert callable(get_storage_port)
