"""Reads a Task's current GitHub issue link status (feature 016, FR-013/FR-014). A read, never a
sync mechanism — Agenith remains the source of truth (FR-013); GitHub-side state changes are never
written back here.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.integrations.github.domain.entities import TaskGithubRef
from agenith.integrations.github.infrastructure.repository import GithubRepository


def get_issue_status(db: DbSession, task_id: uuid.UUID) -> TaskGithubRef | None:
    repo = GithubRepository(db)
    return repo.get_task_github_ref(task_id)
