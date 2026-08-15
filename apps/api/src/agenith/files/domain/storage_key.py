"""Builds tenant-prefixed storage keys from stable identifiers, never names (FR-002, research.md
Decision 5): `{environment}/{organization_id}/{project_id}/{file_id}/{safe_filename}`.
"""

from __future__ import annotations

import uuid


def build_storage_key(
    environment: str,
    organization_id: uuid.UUID,
    project_id: uuid.UUID,
    file_id: uuid.UUID,
    safe_filename: str,
) -> str:
    return f"{environment}/{organization_id}/{project_id}/{file_id}/{safe_filename}"
