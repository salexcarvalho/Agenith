"""Orchestrates a gateway invocation for the calling Project/user context (feature 011).

Sequencing (FR-003/FR-006/FR-007): catalog-eligibility is checked BEFORE any provider call or
usage-record creation (rejection = zero records). Once dispatched, exactly one usage record is
created — success or failure — never zero and never more than one, and streaming produces
exactly one record at stream completion, not per-chunk (FR-006, T023).

Constitution XI: the decrypted API key lives only in this function's local scope for the
duration of the outbound call and is never passed to `record_usage`/logging/response models.
"""
from __future__ import annotations

import uuid
from collections.abc import Iterator

from sqlalchemy.orm import Session as DbSession

from agenith.ai.application.calculate_cost import calculate_cost
from agenith.ai.application.record_usage import record_usage
from agenith.ai.domain import gateway
from agenith.ai.domain.adapters.base import NormalizedRequest, NormalizedResponse
from agenith.ai.domain.errors import ModelNotEligible, NoCredentialForProvider, ProviderCallFailed
from agenith.ai.infrastructure.encryption import CredentialCipher
from agenith.ai.infrastructure.repository import AiCatalogRepository


def _check_model_eligible(repo: AiCatalogRepository, workspace_id: uuid.UUID, organization_id: uuid.UUID, provider: str, model_id: str) -> None:
    entries = repo.get_effective_catalog(workspace_id, organization_id)
    credentials_by_id = {c.id: c.provider for c in repo.list_credentials(organization_id)}
    eligible = any(
        credentials_by_id.get(e.provider_credential_id) == provider and e.model_id == model_id for e in entries
    )
    if not eligible:
        raise ModelNotEligible(f"{provider}/{model_id}")


def _dispatch(
    db: DbSession,
    encryption_key: str,
    organization_id: uuid.UUID,
    provider: str,
    model_id: str,
    messages: list[dict],
    transport=None,
) -> gateway.GatewayInvocationResult:
    repo = AiCatalogRepository(db)
    credential = repo.get_credential_by_provider(organization_id, provider)
    if credential is None:
        raise NoCredentialForProvider(provider)

    cipher = CredentialCipher(encryption_key)
    api_key = cipher.decrypt(credential.encrypted_value)
    try:
        return gateway.invoke(provider, api_key, NormalizedRequest(model_id=model_id, messages=messages), transport=transport)
    finally:
        del api_key


def invoke_gateway(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    workspace_id: uuid.UUID,
    project_id: uuid.UUID | None,
    provider: str,
    model_id: str,
    messages: list[dict],
    transport=None,
) -> tuple[NormalizedResponse, uuid.UUID]:
    """Returns (normalized_response, usage_record_id) on success.

    Raises ModelNotEligible (no record created) or ProviderCallFailed (record created with
    status=failure before the exception propagates).
    """
    repo = AiCatalogRepository(db)
    _check_model_eligible(repo, workspace_id, organization_id, provider, model_id)

    result = _dispatch(db, encryption_key, organization_id, provider, model_id, messages, transport=transport)

    if result.status == "success":
        response = result.response
        assert response is not None
        estimated_cost, _available = calculate_cost(
            repo, organization_id, provider, model_id, response.input_tokens, response.output_tokens
        )
        usage = record_usage(
            repo,
            organization_id=organization_id,
            workspace_id=workspace_id,
            project_id=project_id,
            user_id=actor_user_id,
            provider=provider,
            model_id=model_id,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            latency_ms=result.latency_ms,
            status="success",
            error_code=None,
            estimated_cost=estimated_cost,
        )
        return response, usage.id

    record_usage(
        repo,
        organization_id=organization_id,
        workspace_id=workspace_id,
        project_id=project_id,
        user_id=actor_user_id,
        provider=provider,
        model_id=model_id,
        input_tokens=None,
        output_tokens=None,
        latency_ms=result.latency_ms,
        status="failure",
        error_code=result.error_code,
        estimated_cost=None,
    )
    raise ProviderCallFailed(result.error_code or "provider_call_failed")


_STREAM_CHUNK_SIZE = 40


def invoke_gateway_stream(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    workspace_id: uuid.UUID,
    project_id: uuid.UUID | None,
    provider: str,
    model_id: str,
    messages: list[dict],
    transport=None,
) -> Iterator[dict]:
    """Yields normalized chunks, terminated by one final chunk carrying `usage_record_id`.

    Exactly one usage record is created here, at generator completion — not per chunk
    (FR-006, T023). Eligibility/failure handling mirrors `invoke_gateway`.
    """
    response, usage_record_id = invoke_gateway(
        db,
        encryption_key,
        actor_user_id,
        organization_id,
        workspace_id,
        project_id,
        provider,
        model_id,
        messages,
        transport=transport,
    )

    content = response.content
    for i in range(0, len(content), _STREAM_CHUNK_SIZE):
        yield {"delta": content[i : i + _STREAM_CHUNK_SIZE], "done": False}

    yield {
        "delta": "",
        "done": True,
        "finish_reason": response.finish_reason,
        "usage_record_id": str(usage_record_id),
    }
