from typing import Protocol


class StoragePort(Protocol):
    def ping(self) -> bool:
        """Return True when the storage backend is reachable, False otherwise. Never raises."""
        ...

    def presigned_upload_url(self, key: str, content_type: str, max_size_bytes: int) -> str:
        """Return a short-lived presigned PUT URL scoped to `key`/`content_type` (feature 008)."""
        ...

    def presigned_download_url(self, key: str) -> str:
        """Return a short-lived presigned GET URL for `key` (feature 008)."""
        ...

    def delete(self, key: str) -> None:
        """Remove the object at `key`. Idempotent — does not raise if already absent (feature 008)."""
        ...
