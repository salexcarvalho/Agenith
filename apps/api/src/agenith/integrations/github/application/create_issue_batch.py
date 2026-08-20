"""Batch GitHub issue creation (feature 032, US1).

One human decision, one 013 EXTERNAL_WRITE check for the whole batch: up-front
validation rejects the entire selection before any policy check or GitHub call; a
blocked batch stashes task ids in the request's action_context (016's stash pattern)
and sends nothing; execution loops 016's GitHub boundary per task, reporting per-task
outcomes — external writes are not transactional, so created issues never roll back.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.application.check_policy import check_policy
from agenith.approvals.domain.entities import PolicyCheckOutcome, RequestStatus, RiskClass
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.config import Settings
from agenith.integrations.github.application.create_issue import _call_github_and_record
from agenith.integrations.github.domain.errors import (
    DuplicateIssueLink,
    GithubCallFailed,
    NoRepositoryLinked,
)
from agenith.integrations.github.infrastructure.repository import GithubRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.tasks.infrastructure.repository import TaskRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

BATCH_MAX_TASKS = 30


class EmptySelection(Exception):
    """The batch has no task ids (spec edge case)."""


class BatchTooLarge(Exception):
    """More than BATCH_MAX_TASKS ids (GitHub secondary rate limits, research D4)."""


@dataclass(frozen=True)
class BatchOutcome:
    task_id: uuid.UUID
    status: str  # "created" | "failed"
    issue_url: str | None = None
    error: str | None = None


@dataclass(frozen=True)
class BatchResult:
    outcomes: list[BatchOutcome] = field(default_factory=list)
    blocked_approval_request_id: uuid.UUID | None = None


def create_issue_batch(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    task_ids: list[uuid.UUID],
    settings: Settings,
) -> BatchResult:
    # FR-002: whole-batch validation before anything else.
    if not task_ids:
        raise EmptySelection()
    if len(task_ids) > BATCH_MAX_TASKS:
        raise BatchTooLarge()

    task_repo = TaskRepository(db)
    github_repo = GithubRepository(db)
    tasks = []
    for task_id in task_ids:
        task = task_repo.get_task_by_id(task_id)
        if task is None or task.project_id != project_id:
            from agenith.tasks.domain.errors import TaskNotFound

            raise TaskNotFound(str(task_id))
        if github_repo.get_active_task_github_ref(task_id) is not None:
            raise DuplicateIssueLink(str(task_id))
        tasks.append(task)

    links = github_repo.list_repository_links(project_id)
    if not links:
        raise NoRepositoryLinked(str(project_id))
    link = links[0]

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    # One policy check for the whole batch (FR-003); an approved prior request re-drives.
    approval_repo = ApprovalRepository(db)
    prior = None
    for request in approval_repo.list_requests_for_project(project_id):
        context = request.action_context or {}
        if (
            context.get("kind") == "github_issue_batch"
            and context.get("task_ids") == [str(t) for t in task_ids]
            and request.status == RequestStatus.APPROVED
        ):
            prior = request
            break

    if prior is None:
        outcome, request_id = check_policy(
            db,
            RiskClass.EXTERNAL_WRITE,
            project_id,
            actor_user_id,
            action_context={
                "kind": "github_issue_batch",
                "task_ids": [str(t) for t in task_ids],
                "repository_link_id": str(link.id),
            },
            workspace_id=workspace.id,
            organization_id=workspace.organization_id,
            settings=settings,
        )
        if outcome not in (PolicyCheckOutcome.PROCEED, PolicyCheckOutcome.PROCEED_WITH_LOG):
            return BatchResult(blocked_approval_request_id=request_id)

    # FR-004: per-task execution at 016's boundary; failures isolated, no rollback.
    outcomes: list[BatchOutcome] = []
    for task in tasks:
        try:
            ref = _call_github_and_record(
                db,
                encryption_key,
                actor_user_id,
                task.id,
                project_id,
                workspace.organization_id,
                link.id,
                task.title,
                task.description or "",
                approval_request_id=prior.id if prior else None,
            )
            outcomes.append(BatchOutcome(task_id=task.id, status="created", issue_url=ref.external_url))
        except GithubCallFailed as exc:
            outcomes.append(BatchOutcome(task_id=task.id, status="failed", error=str(exc)))

    return BatchResult(outcomes=outcomes)
