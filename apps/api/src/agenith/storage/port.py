from typing import Protocol


class StoragePort(Protocol):
    def ping(self) -> bool:
        """Return True when the storage backend is reachable, False otherwise. Never raises."""
        ...
