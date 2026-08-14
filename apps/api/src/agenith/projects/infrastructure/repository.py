"""Project repository (CRUD and tenant-aware visibility queries)."""

from __future__ import annotations

import uuid

from sqlalchemy import and_
from sqlalchemy.orm import Session as DbSession

from agenith.projects.domain.entities import Project, ProjectVisibility
from agenith.projects.infrastructure.models import ProjectModel


class ProjectRepository:
    """Repository for Project persistence."""

    def __init__(self, db: DbSession):
        self.db = db

    def create(
        self,
        id: uuid.UUID,
        workspace_id: uuid.UUID,
        name: str,
        visibility: ProjectVisibility,
        created_by: uuid.UUID,
        created_at,
        updated_at,
    ) -> Project:
        """Create and persist a new Project."""
        model = ProjectModel(
            id=id,
            workspace_id=workspace_id,
            name=name,
            visibility=visibility,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
        )
        self.db.add(model)
        self.db.flush()
        return self._model_to_entity_required(model)

    def get_by_id(self, project_id: uuid.UUID) -> Project | None:
        """Get a Project by ID (no access control — caller must check membership)."""
        model = self.db.query(ProjectModel).filter_by(id=project_id).first()
        return self._model_to_entity_required(model) if model is not None else None

    def list_visible_in_workspace(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, include_archived: bool = False
    ) -> list[tuple[Project, bool]]:
        """List Projects visible to a user in a Workspace.

        Returns list of (Project, is_member) tuples:
        - is_member=True: user has ProjectMembership (PRIVATE or WORKSPACE)
        - is_member=False: WORKSPACE visibility only, user is not a member

        Per FR-012, WORKSPACE visibility is listing-only for non-members.
        """
        from agenith.memberships.infrastructure.models import ProjectMembershipModel

        query = self.db.query(ProjectModel).filter_by(workspace_id=workspace_id)

        if not include_archived:
            query = query.filter(ProjectModel.archived_at.is_(None))

        projects = query.all()
        result = []

        for project_model in projects:
            # Check if user is a member
            has_membership = (
                self.db.query(ProjectMembershipModel)
                .filter(
                    and_(
                        ProjectMembershipModel.project_id == project_model.id,
                        ProjectMembershipModel.user_id == user_id,
                    )
                )
                .first()
                is not None
            )

            # Determine if project is visible
            if project_model.visibility == ProjectVisibility.PRIVATE:
                # PRIVATE: only members
                if has_membership:
                    result.append((self._model_to_entity_required(project_model), True))
            else:
                # WORKSPACE: members + non-members (with is_member flag)
                result.append((self._model_to_entity_required(project_model), has_membership))

        return result

    def list_for_member(self, user_id: uuid.UUID, include_archived: bool = False) -> list[Project]:
        """List all Projects where user has explicit ProjectMembership.

        Used by project switcher (FR-013) and home aggregation (FR-015).
        Excludes WORKSPACE-visibility projects where user can only see listings but isn't a member.
        """
        from agenith.memberships.infrastructure.models import ProjectMembershipModel

        models = (
            self.db.query(ProjectModel)
            .join(
                ProjectMembershipModel,
                ProjectModel.id == ProjectMembershipModel.project_id,
            )
            .filter(ProjectMembershipModel.user_id == user_id)
        )

        if not include_archived:
            models = models.filter(ProjectModel.archived_at.is_(None))

        return [self._model_to_entity_required(model) for model in models.all()]

    def update(self, project_id: uuid.UUID, **fields) -> Project | None:
        """Update a Project."""
        model = self.db.query(ProjectModel).filter_by(id=project_id).first()
        if not model:
            return None
        for key, value in fields.items():
            if hasattr(model, key):
                setattr(model, key, value)
        self.db.flush()
        return self._model_to_entity_required(model)

    @staticmethod
    def _model_to_entity_required(model: ProjectModel) -> Project:
        """Convert a model to a domain entity."""
        return Project(
            id=model.id,
            workspace_id=model.workspace_id,
            name=model.name,
            visibility=model.visibility,
            archived_at=model.archived_at,
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
