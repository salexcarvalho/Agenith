"""FastAPI dependency for StoragePort (feature 008).

Separate from main.py's own `_storage` instance (used only for the health/ready check) to
avoid a circular import — main.py imports every feature router, so a feature router cannot
import back from main.py. Both instances are built from the same Settings singleton and are
functionally interchangeable; tests override this dependency directly via
`app.dependency_overrides[get_storage_port]` with a fake StoragePort implementation
(SC-005 swappability), never hitting a real S3-compatible endpoint.
"""

from __future__ import annotations

from functools import lru_cache

from agenith.config import get_settings
from agenith.storage.port import StoragePort
from agenith.storage.s3_adapter import S3StorageAdapter


@lru_cache
def _default_storage() -> S3StorageAdapter:
    return S3StorageAdapter(get_settings())


def get_storage_port() -> StoragePort:
    return _default_storage()
