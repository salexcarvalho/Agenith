from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.domain.entities import AiModelCatalogEntry
from agenith.ai.infrastructure.repository import AiCatalogRepository


def get_effective_catalog(
    db: DbSession, workspace_id: uuid.UUID, organization_id: uuid.UUID
) -> list[AiModelCatalogEntry]:
    return AiCatalogRepository(db).get_effective_catalog(workspace_id, organization_id)
