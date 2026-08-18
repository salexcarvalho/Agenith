"""Organization repository (CRUD and tenant-aware queries)."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.organizations.domain.entities import Organization
from agenith.organizations.infrastructure.models import OrganizationModel


class OrganizationRepository:
    """Repository for Organization persistence."""

    def __init__(self, db: DbSession):
        self.db = db

    def create(
        self,
        id: uuid.UUID,
        name: str,
        created_by: uuid.UUID,
        created_at,
        updated_at,
    ) -> Organization:
        """Create and persist a new Organization."""
        model = OrganizationModel(
            id=id,
            name=name,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
        )
        self.db.add(model)
        self.db.flush()
        return self._model_to_entity_required(model)

    def get_by_id(self, organization_id: uuid.UUID) -> Organization | None:
        """Get an Organization by ID (no access control — caller must check membership)."""
        model = self.db.query(OrganizationModel).filter_by(id=organization_id).first()
        return self._model_to_entity_required(model) if model else None

    def list_for_user(self, user_id: uuid.UUID) -> list[Organization]:
        """List Organizations where the user has a membership."""
        return [organization for organization, _role in self.list_for_user_with_role(user_id)]

    def list_for_user_with_role(self, user_id: uuid.UUID) -> list[tuple[Organization, str]]:
        """List Organizations where the user has a membership, paired with that membership role.

        The role travels with the listing because callers (the Web organization settings screen
        above all) need to know whether the user may administer an Organization before rendering
        owner-only surfaces; a second round trip per organization to find that out would be both
        chattier and racier.
        """
        from agenith.memberships.infrastructure.models import OrganizationMembershipModel

        rows = (
            self.db.query(OrganizationModel, OrganizationMembershipModel.role)
            .join(
                OrganizationMembershipModel,
                OrganizationModel.id == OrganizationMembershipModel.organization_id,
            )
            .filter(OrganizationMembershipModel.user_id == user_id)
            .all()
        )
        return [
            (self._model_to_entity_required(model), getattr(role, "value", str(role)))
            for model, role in rows
        ]

    def update(self, organization_id: uuid.UUID, **fields) -> Organization | None:
        """Update an Organization."""
        model = self.db.query(OrganizationModel).filter_by(id=organization_id).first()
        if not model:
            return None
        for key, value in fields.items():
            if hasattr(model, key):
                setattr(model, key, value)
        self.db.flush()
        return self._model_to_entity_required(model)

    @staticmethod
    def _model_to_entity_required(model: OrganizationModel) -> Organization:
        """Convert a model to a domain entity."""
        return Organization(
            id=model.id,
            name=model.name,
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
