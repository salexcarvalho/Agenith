"""Workspace repository (CRUD, tenant-aware queries, and archive validation)."""

from __future__ import annotations

import uuid

from sqlalchemy import and_
from sqlalchemy.orm import Session as DbSession

from agenith.workspaces.domain.entities import Workspace
from agenith.workspaces.infrastructure.models import WorkspaceModel


class WorkspaceRepository:
    """Repository for Workspace persistence."""

    def __init__(self, db: DbSession):
        self.db = db

    def create(
        self,
        id: uuid.UUID,
        organization_id: uuid.UUID,
        name: str,
        is_default: bool,
        created_by: uuid.UUID,
        created_at,
        updated_at,
    ) -> Workspace:
        """Create and persist a new Workspace."""
        model = WorkspaceModel(
            id=id,
            organization_id=organization_id,
            name=name,
            is_default=is_default,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
        )
        self.db.add(model)
        self.db.flush()
        return self._model_to_entity_required(model)

    def get_by_id(self, workspace_id: uuid.UUID) -> Workspace | None:
        """Get a Workspace by ID (no access control — caller must check membership)."""
        model = self.db.query(WorkspaceModel).filter_by(id=workspace_id).first()
        return self._model_to_entity_required(model) if model is not None else None

    def list_for_organization(
        self, organization_id: uuid.UUID, include_archived: bool = False
    ) -> list[Workspace]:
        """List Workspaces for an Organization."""
        query = self.db.query(WorkspaceModel).filter_by(organization_id=organization_id)
        if not include_archived:
            query = query.filter(WorkspaceModel.archived_at.is_(None))
        return [self._model_to_entity_required(model) for model in query.all()]

    def count_active_projects(self, workspace_id: uuid.UUID) -> int:
        """Count non-archived Projects in a Workspace (used by archive-block in FR-006)."""
        from agenith.projects.infrastructure.models import ProjectModel

        return (
            self.db.query(ProjectModel)
            .filter(
                and_(
                    ProjectModel.workspace_id == workspace_id,
                    ProjectModel.archived_at.is_(None),
                )
            )
            .count()
        )

    def update(self, workspace_id: uuid.UUID, **fields) -> Workspace | None:
        """Update a Workspace."""
        model = self.db.query(WorkspaceModel).filter_by(id=workspace_id).first()
        if not model:
            return None
        for key, value in fields.items():
            if hasattr(model, key):
                setattr(model, key, value)
        self.db.flush()
        return self._model_to_entity_required(model)

    @staticmethod
    def _model_to_entity_required(model: WorkspaceModel) -> Workspace:
        """Convert a model to a domain entity."""
        return Workspace(
            id=model.id,
            organization_id=model.organization_id,
            name=model.name,
            is_default=model.is_default,
            archived_at=model.archived_at,
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
