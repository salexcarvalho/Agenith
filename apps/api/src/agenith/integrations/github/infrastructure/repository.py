from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.integrations.github.domain.entities import (
    GithubConnection,
    GithubRepositoryLink,
    TaskGithubRef,
    TaskGithubRefStatus,
)
from agenith.integrations.github.infrastructure.models import (
    GithubConnectionModel,
    GithubRepositoryLinkModel,
)
from agenith.tasks.infrastructure.models import TaskGithubRefModel


class GithubRepository:
    def __init__(self, db: DbSession):
        self.db = db

    # --- Connection ---

    def get_active_connection(self, organization_id: uuid.UUID) -> GithubConnection | None:
        model = self.db.execute(
            select(GithubConnectionModel).where(
                GithubConnectionModel.organization_id == organization_id,
                GithubConnectionModel.revoked_at.is_(None),
            )
        ).scalar_one_or_none()
        return self._connection_to_entity(model) if model else None

    def create_connection(
        self,
        organization_id: uuid.UUID,
        encrypted_credential: bytes,
        masked_display: str,
        github_account_login: str,
        connected_by: uuid.UUID,
    ) -> GithubConnection:
        model = GithubConnectionModel(
            id=uuid.uuid4(),
            organization_id=organization_id,
            encrypted_credential=encrypted_credential,
            masked_display=masked_display,
            github_account_login=github_account_login,
            connected_by=connected_by,
            created_at=datetime.now(UTC),
            revoked_at=None,
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._connection_to_entity(model)

    def revoke_connection(self, connection_id: uuid.UUID) -> None:
        model = self.db.get(GithubConnectionModel, connection_id)
        assert model is not None
        model.revoked_at = datetime.now(UTC)
        self.db.commit()

    # --- Repository links ---

    def create_repository_link(
        self,
        project_id: uuid.UUID,
        connection_id: uuid.UUID,
        repository_owner: str,
        repository_name: str,
        linked_by: uuid.UUID,
    ) -> GithubRepositoryLink:
        model = GithubRepositoryLinkModel(
            id=uuid.uuid4(),
            project_id=project_id,
            connection_id=connection_id,
            repository_owner=repository_owner,
            repository_name=repository_name,
            linked_by=linked_by,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._link_to_entity(model)

    def list_repository_links(self, project_id: uuid.UUID) -> list[GithubRepositoryLink]:
        models = self.db.execute(
            select(GithubRepositoryLinkModel)
            .where(GithubRepositoryLinkModel.project_id == project_id)
            .order_by(GithubRepositoryLinkModel.created_at)
        ).scalars().all()
        return [self._link_to_entity(m) for m in models]

    def get_repository_link_by_id(self, link_id: uuid.UUID) -> GithubRepositoryLink | None:
        model = self.db.get(GithubRepositoryLinkModel, link_id)
        return self._link_to_entity(model) if model else None

    # --- Task GitHub refs ---

    def get_active_task_github_ref(self, task_id: uuid.UUID) -> TaskGithubRef | None:
        """Returns the ref only if `external_id` is populated (FR-012's clarified eligibility
        rule) — a Task with no row, or a row without a populated external_id, is eligible for a
        fresh creation attempt (research.md Decision 3: a failed attempt writes no row at all)."""
        model = self.db.execute(
            select(TaskGithubRefModel).where(
                TaskGithubRefModel.task_id == task_id, TaskGithubRefModel.external_id.is_not(None)
            )
        ).scalar_one_or_none()
        return self._ref_to_entity(model) if model else None

    def create_task_github_ref(
        self,
        task_id: uuid.UUID,
        external_id: str,
        external_url: str,
        approval_request_id: uuid.UUID | None,
        repository_link_id: uuid.UUID,
    ) -> TaskGithubRef:
        """Writes the row ONLY after a successful GitHub call (research.md Decision 3) —
        external_id/external_url/status are all set together in this single insert, never in two
        separate writes that could leave a partial state."""
        model = TaskGithubRefModel(
            id=uuid.uuid4(),
            task_id=task_id,
            created_at=datetime.now(UTC),
            external_id=external_id,
            external_url=external_url,
            status=TaskGithubRefStatus.CREATED.value,
            approval_request_id=approval_request_id,
            repository_link_id=repository_link_id,
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._ref_to_entity(model)

    def get_task_github_ref(self, task_id: uuid.UUID) -> TaskGithubRef | None:
        model = self.db.execute(
            select(TaskGithubRefModel).where(TaskGithubRefModel.task_id == task_id)
        ).scalar_one_or_none()
        return self._ref_to_entity(model) if model else None

    # --- Conversion helpers ---

    # --- Webhook secret (feature 033) ---

    def set_webhook_secret(self, connection_id: uuid.UUID, encrypted_secret: bytes) -> None:
        model = self.db.get(GithubConnectionModel, connection_id)
        if model is None:
            raise ValueError("connection not found")
        model.encrypted_webhook_secret = encrypted_secret
        self.db.flush()

    def get_encrypted_webhook_secret(self, organization_id: uuid.UUID) -> bytes | None:
        model = self.db.execute(
            select(GithubConnectionModel).where(
                GithubConnectionModel.organization_id == organization_id,
                GithubConnectionModel.revoked_at.is_(None),
            )
        ).scalar_one_or_none()
        return model.encrypted_webhook_secret if model else None

    def _connection_to_entity(self, model: GithubConnectionModel) -> GithubConnection:
        return GithubConnection(
            id=model.id,
            organization_id=model.organization_id,
            encrypted_credential=model.encrypted_credential,
            masked_display=model.masked_display,
            github_account_login=model.github_account_login,
            connected_by=model.connected_by,
            created_at=model.created_at,
            revoked_at=model.revoked_at,
        )

    def _link_to_entity(self, model: GithubRepositoryLinkModel) -> GithubRepositoryLink:
        return GithubRepositoryLink(
            id=model.id,
            project_id=model.project_id,
            connection_id=model.connection_id,
            repository_owner=model.repository_owner,
            repository_name=model.repository_name,
            linked_by=model.linked_by,
            created_at=model.created_at,
        )

    def _ref_to_entity(self, model: TaskGithubRefModel) -> TaskGithubRef:
        return TaskGithubRef(
            id=model.id,
            task_id=model.task_id,
            created_at=model.created_at,
            external_id=model.external_id,
            external_url=model.external_url,
            status=TaskGithubRefStatus(model.status) if model.status else None,
            approval_request_id=model.approval_request_id,
            repository_link_id=model.repository_link_id,
        )
