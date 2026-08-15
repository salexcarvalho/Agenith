"""Framework-free domain dataclasses for GitHub Integration (feature 016, Constitution VII)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class TaskGithubRefStatus(str, Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    CREATED = "created"


@dataclass(frozen=True)
class GithubConnection:
    id: uuid.UUID
    organization_id: uuid.UUID
    encrypted_credential: bytes
    masked_display: str
    github_account_login: str
    connected_by: uuid.UUID
    created_at: datetime
    revoked_at: datetime | None


@dataclass(frozen=True)
class GithubRepositoryLink:
    id: uuid.UUID
    project_id: uuid.UUID
    connection_id: uuid.UUID
    repository_owner: str
    repository_name: str
    linked_by: uuid.UUID
    created_at: datetime


@dataclass(frozen=True)
class TaskGithubRef:
    """Extends 007's inert extensibility point with real fields (feature 016)."""

    id: uuid.UUID
    task_id: uuid.UUID
    created_at: datetime
    external_id: str | None
    external_url: str | None
    status: TaskGithubRefStatus | None
    approval_request_id: uuid.UUID | None
    repository_link_id: uuid.UUID | None
