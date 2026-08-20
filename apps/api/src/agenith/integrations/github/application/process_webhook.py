"""Feature 033 — inbound webhook processing (ADR-0014).

Pure mirror: a delivery updates only mirrored external state (issue state, PR/commit/check
items) on existing task_github_refs links — never a Task domain field. Divergence is derived
here; the only domain write (auto-move, US3) is opt-in and goes through 013 elsewhere.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.ai.infrastructure.encryption import CredentialCipher
from agenith.boards.infrastructure.repository import BoardRepository
from agenith.integrations.github.domain.webhook import (
    IssueEvent,
    RefItemEvent,
    parse_event,
    verify_signature,
)
from agenith.integrations.github.infrastructure.models import (
    GithubConnectionModel,
    GithubRefItemModel,
    GithubRepositoryLinkModel,
    WebhookDeliveryModel,
)
from agenith.tasks.infrastructure.models import TaskGithubRefModel, TaskModel


class InvalidWebhookSignature(Exception):
    """Uniform rejection — covers missing secret, bad header and bad digest alike."""


@dataclass(frozen=True)
class WebhookResult:
    outcome: str  # applied | duplicate | unsupported | no_match | stale


def _linked_refs_for_issue(
    db: DbSession, organization_id: uuid.UUID, repository_full_name: str, issue_number: int
) -> list[TaskGithubRefModel]:
    if "/" not in repository_full_name:
        return []
    owner, name = repository_full_name.split("/", 1)
    return list(
        db.execute(
            select(TaskGithubRefModel)
            .join(
                GithubRepositoryLinkModel,
                TaskGithubRefModel.repository_link_id == GithubRepositoryLinkModel.id,
            )
            .join(
                GithubConnectionModel,
                GithubRepositoryLinkModel.connection_id == GithubConnectionModel.id,
            )
            .where(
                GithubConnectionModel.organization_id == organization_id,
                GithubRepositoryLinkModel.repository_owner == owner,
                GithubRepositoryLinkModel.repository_name == name,
                TaskGithubRefModel.external_id == str(issue_number),
            )
        )
        .scalars()
        .all()
    )


def _last_column_id(db: DbSession, task_id: uuid.UUID) -> uuid.UUID | None:
    task = db.get(TaskModel, task_id)
    if task is None:
        return None
    columns = BoardRepository(db).list_columns_for_board(task.board_id)
    if not columns:
        return None
    return max(columns, key=lambda c: c.position).id


def recompute_divergence(db: DbSession, task_id: uuid.UUID) -> None:
    """Diverged := mirrored issue closed while the task is not in its board's last column.
    Called on mirror writes and again when a human moves the task (clearing it)."""
    refs = list(
        db.execute(
            select(TaskGithubRefModel).where(TaskGithubRefModel.task_id == task_id)
        ).scalars()
    )
    if not refs:
        return
    task = db.get(TaskModel, task_id)
    last_column = _last_column_id(db, task_id)
    for ref in refs:
        if ref.external_id is None:
            continue
        ref.diverged = bool(
            ref.issue_state == "closed"
            and task is not None
            and last_column is not None
            and task.column_id != last_column
        )
    db.flush()


def _apply_issue_event(
    db: DbSession, organization_id: uuid.UUID, event: IssueEvent
) -> str:
    refs = _linked_refs_for_issue(
        db, organization_id, event.repository_full_name, event.issue_number
    )
    if not refs:
        return "no_match"
    applied = False
    for ref in refs:
        if (
            event.updated_at is not None
            and ref.issue_state_updated_at is not None
            and event.updated_at <= ref.issue_state_updated_at
        ):
            continue  # out-of-order: older than the mirrored state (spec edge case)
        ref.issue_state = event.state
        ref.issue_state_updated_at = event.updated_at or ref.issue_state_updated_at
        ref.status = event.state
        applied = True
        db.flush()
        recompute_divergence(db, ref.task_id)
        if event.state == "closed":
            from agenith.integrations.github.application.sync_settings import maybe_auto_move

            task = db.get(TaskModel, ref.task_id)
            if task is not None:
                maybe_auto_move(db, task.project_id, ref.task_id)
                recompute_divergence(db, ref.task_id)
    return "applied" if applied else "stale"


def _upsert_ref_item(db: DbSession, ref_id: uuid.UUID, item: RefItemEvent) -> None:
    existing = db.execute(
        select(GithubRefItemModel).where(
            GithubRefItemModel.ref_id == ref_id,
            GithubRefItemModel.kind == item.kind,
            GithubRefItemModel.identifier == item.identifier,
        )
    ).scalar_one_or_none()
    if existing is not None:
        existing.state = item.state
        existing.url = item.url or existing.url
    else:
        db.add(
            GithubRefItemModel(
                ref_id=ref_id, kind=item.kind, identifier=item.identifier,
                url=item.url, state=item.state,
            )
        )
    db.flush()


def _apply_ref_items(
    db: DbSession, organization_id: uuid.UUID, items: list[RefItemEvent]
) -> str:
    matched = False
    for item in items:
        ref_ids: set[uuid.UUID] = set()
        for number in item.issue_numbers:
            if number >= 0:
                for ref in _linked_refs_for_issue(
                    db, organization_id, item.repository_full_name, number
                ):
                    ref_ids.add(ref.id)
            else:
                # negative marks "match via an already-mirrored PR number" (check_suite)
                rows = db.execute(
                    select(GithubRefItemModel.ref_id).where(
                        GithubRefItemModel.kind == "pr",
                        GithubRefItemModel.identifier == str(-number),
                    )
                ).all()
                ref_ids.update(row[0] for row in rows)
        for ref_id in ref_ids:
            _upsert_ref_item(db, ref_id, item)
            matched = True
    return "applied" if matched else "no_match"


def process_webhook(
    db: DbSession,
    encryption_key: str,
    organization_id: uuid.UUID,
    event: str,
    delivery_id: str,
    payload_body: bytes,
    signature_header: str | None,
) -> WebhookResult:
    encrypted = None
    try:
        from agenith.integrations.github.infrastructure.repository import GithubRepository

        encrypted = GithubRepository(db).get_encrypted_webhook_secret(organization_id)
    except Exception:  # noqa: BLE001 - uniform rejection below
        encrypted = None
    if encrypted is None:
        raise InvalidWebhookSignature()
    secret = CredentialCipher(encryption_key).decrypt(encrypted)
    if not verify_signature(secret, payload_body, signature_header):
        raise InvalidWebhookSignature()

    duplicate = db.execute(
        select(WebhookDeliveryModel).where(WebhookDeliveryModel.delivery_id == delivery_id)
    ).scalar_one_or_none()
    if duplicate is not None:
        return WebhookResult(outcome="duplicate")

    try:
        payload = json.loads(payload_body)
    except ValueError:
        payload = {}

    parsed = parse_event(event, payload if isinstance(payload, dict) else {})
    if parsed is None:
        outcome = "unsupported"
    elif isinstance(parsed, IssueEvent):
        outcome = _apply_issue_event(db, organization_id, parsed)
    else:
        outcome = _apply_ref_items(db, organization_id, parsed)

    db.add(
        WebhookDeliveryModel(
            organization_id=organization_id, delivery_id=delivery_id,
            event=event, outcome=outcome,
        )
    )
    db.flush()
    return WebhookResult(outcome=outcome)
