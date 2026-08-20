"""Creates a GitHub issue for a Task, gated by 013's `check_policy()` (feature 016, FR-008/FR-009/
FR-010/FR-011/FR-012, research.md Decision 3's exact ordering).

Design note on draft/title/body: research.md Decision 3 explicitly says NO `TaskGithubRef` row
exists until a successful GitHub call — there is no persisted "draft" row to read title/body back
from. `request_issue_draft.py` (US2) only ever returns a suggested title/body for the caller to
review/edit client-side (FR-006); this function's `title`/`body` parameters are the actual content
to submit. When policy resolution is HUMAN_REQUIRED, the title/body/repository target are stashed
in 013's own `ApprovalRequest.action_context` (013's existing, already-persisted field) rather than
inventing a second pending-state store — `finalize_issue_creation` reads them back from there once
the request resolves (same poll-on-read pattern 015 established for its own approval-gated export).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.infrastructure.encryption import CredentialCipher
from agenith.approvals.application.check_policy import check_policy
from agenith.approvals.domain.entities import PolicyCheckOutcome, RequestStatus, RiskClass
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.config import Settings
from agenith.integrations.github.domain.entities import TaskGithubRef
from agenith.integrations.github.domain.errors import (
    DuplicateIssueLink,
    GithubCallFailed,
    NoRepositoryLinked,
)
from agenith.integrations.github.domain.github_client import GithubClient
from agenith.integrations.github.infrastructure.repository import GithubRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType
from agenith.observability.correlation import execution_context, new_correlation_id
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.tasks.domain.branch_name import branch_suggestion
from agenith.tasks.infrastructure.repository import TaskRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


def request_issue_creation(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    task_id: uuid.UUID,
    title: str,
    body: str,
    settings: Settings,
) -> tuple[TaskGithubRef | None, uuid.UUID | None]:
    """Returns (ref, approval_request_id). `ref` is populated only on an immediate finalize
    (AUTO/SUPERVISED); otherwise `approval_request_id` carries the pending request id and no
    GitHub call has been made yet.
    """
    repo = GithubRepository(db)
    task_repo = TaskRepository(db)
    task = task_repo.get_task_by_id(task_id)
    assert task is not None

    # Step 1 (research.md Decision 3): validate no duplicate, and a repository link exists.
    if repo.get_active_task_github_ref(task_id) is not None:
        raise DuplicateIssueLink(str(task_id))

    links = repo.list_repository_links(task.project_id)
    if not links:
        raise NoRepositoryLinked(str(task.project_id))
    link = links[0]

    project = ProjectRepository(db).get_by_id(task.project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    # Step 2: check_policy() — no separate gate (FR-008). Everything finalize_issue_creation
    # will need later is stashed in action_context now (013's own persisted field).
    outcome, request_id = check_policy(
        db,
        RiskClass.EXTERNAL_WRITE,
        task.project_id,
        actor_user_id,
        action_context={
            "kind": "github_issue_create",
            "task_id": str(task_id),
            "title": title,
            "body": body,
            "repository_link_id": str(link.id),
        },
        workspace_id=workspace.id,
        organization_id=workspace.organization_id,
        settings=settings,
    )

    if outcome not in (PolicyCheckOutcome.PROCEED, PolicyCheckOutcome.PROCEED_WITH_LOG):
        # BLOCKED_PENDING_APPROVAL or BLOCKED_UNCONDITIONALLY — no GitHub call, no row (FR-010).
        return None, request_id

    ref = _call_github_and_record(
        db, encryption_key, actor_user_id, task_id, task.project_id, workspace.organization_id, link.id,
        title, body, approval_request_id=None,
    )
    return ref, request_id


def finalize_issue_creation(db: DbSession, encryption_key: str, request_id: uuid.UUID) -> TaskGithubRef | None:
    """Poll-on-read finalize (mirrors 015's `finalize_export_if_approved`): once the gating
    ApprovalRequest resolves to approved, makes the GitHub call and writes the row. Returns None
    if the request isn't approved yet, was rejected, or the ref already exists.
    """
    approval_repo = ApprovalRepository(db)
    request = approval_repo.get_request_by_id(request_id)
    if request is None or request.status != RequestStatus.APPROVED:
        return None

    action_context = request.action_context
    if action_context.get("kind") != "github_issue_create":
        return None

    task_id = uuid.UUID(action_context["task_id"])
    github_repo = GithubRepository(db)
    if github_repo.get_active_task_github_ref(task_id) is not None:
        return None

    task_repo = TaskRepository(db)
    task = task_repo.get_task_by_id(task_id)
    assert task is not None
    project = ProjectRepository(db).get_by_id(task.project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    try:
        return _call_github_and_record(
            db,
            encryption_key,
            request.initiating_actor_id,
            task_id,
            task.project_id,
            workspace.organization_id,
            uuid.UUID(action_context["repository_link_id"]),
            action_context["title"],
            action_context["body"],
            approval_request_id=request_id,
        )
    except GithubCallFailed:
        # An opportunistic finalize attempt (triggered by a plain status read) must not surface
        # as an error on that read — FR-011/FR-012 already make this retry-eligible: no row was
        # written, a later poll (or explicit resubmission) can try again.
        return None


def _call_github_and_record(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    task_id: uuid.UUID,
    project_id: uuid.UUID,
    organization_id: uuid.UUID,
    repository_link_id: uuid.UUID,
    title: str,
    body: str,
    approval_request_id: uuid.UUID | None,
) -> TaskGithubRef:
    repo = GithubRepository(db)
    link = repo.get_repository_link_by_id(repository_link_id)
    assert link is not None
    connection = repo.get_active_connection(organization_id)
    assert connection is not None  # link_repository already required an active connection to exist

    # feature 021 FR-008: every external integration call carries its own correlation identifier
    # in telemetry, generated fresh here since a call has no identity of its own until it succeeds
    # (unlike an AgentRun, which already has `run.id` before its steps execute).
    # Feature 032 FR-005: every created issue carries the traceability footer — the Agenith
    # task reference plus the canonical branch suggestion 033's inbound sync will match on.
    # Applied here so the single (016) and batch (032) paths cannot drift apart.
    task = TaskRepository(db).get_task_by_id(task_id)
    if task is not None and "Agenith task:" not in body:
        suggestion = branch_suggestion(task.id, task.title)
        body = f"{body}\n\n---\nAgenith task: {task.id}\nSuggested branch: `{suggestion}`"

    integration_call_id = new_correlation_id()
    with execution_context(integration_call_id=integration_call_id):
        access_token = CredentialCipher(encryption_key).decrypt(connection.encrypted_credential)
        try:
            issue = GithubClient().create_issue(access_token, link.repository_owner, link.repository_name, title, body)
        finally:
            del access_token
        # A GithubCallFailed here propagates to the caller: no row is written (research.md
        # Decision 3, FR-011/FR-012) — Agenith state stays uncorrupted, retry-eligible.

        ref = repo.create_task_github_ref(
            task_id=task_id,
            external_id=issue.external_id,
            external_url=issue.external_url,
            approval_request_id=approval_request_id,
            repository_link_id=repository_link_id,
        )
        record_audit_event(
            db=db,
            event_type=AuthorizationAuditEventType.GITHUB_ISSUE_CREATED,
            actor_user_id=actor_user_id,
            project_id=project_id,
            event_metadata={"task_id": str(task_id), "external_id": issue.external_id},
        )
        return ref
