"""Lists a Project's finalized exports (feature 015, FR-012). Each read also opportunistically
checks whether any of the Project's pending export requests have since resolved (finalize_export's
poll pattern) so a just-approved export shows up without a separate trigger.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.speckit.domain.entities import SpecKitExport
from agenith.speckit.infrastructure.repository import SpecKitRepository


def get_export_history(db: DbSession, project_id: uuid.UUID) -> list[SpecKitExport]:
    repo = SpecKitRepository(db)
    return repo.list_exports_for_project(project_id)
