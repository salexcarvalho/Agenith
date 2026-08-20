"""AI Provider & Model Catalog API routes (feature 010).

404 (non-enumerating) applies at the Organization/Workspace-membership boundary (FR-016).
Once membership is established, credential-management and catalog-mutation actions are
Organization-OWNER-only and denied with 403 (not 404) — the Organization's existence is
already legitimately known to a member, so there is nothing to hide by returning 404
(contracts/ai-provider-catalog-api.md, read literally — a deliberate deviation from
006-009's blanket non-enumeration policy, human-confirmed in spec.md's clarification).

No separate `ai:catalog:manage` capability was defined by tasks.md T010 — catalog
register/enable/disable reuse `AI_CREDENTIAL_MANAGE` (also Organization-OWNER-only),
since the contract applies the identical "Organization OWNER only" restriction to both.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from agenith.ai.application.configure_provider_credential import configure_provider_credential
from agenith.ai.application.disable_model import disable_model as disable_model_service
from agenith.ai.application.enable_model import enable_model as enable_model_service
from agenith.ai.application.get_effective_catalog import (
    get_effective_catalog as get_effective_catalog_service,
)
from agenith.ai.application.get_usage_dashboard import (
    get_usage_dashboard as get_usage_dashboard_service,
)
from agenith.ai.application.grant_workspace_override_permission import (
    grant_workspace_override_permission as grant_override_permission_service,
)
from agenith.ai.application.invoke_gateway import invoke_gateway, invoke_gateway_stream
from agenith.ai.application.manage_pricing_metadata import (
    list_pricing_metadata,
    set_pricing_metadata,
)
from agenith.ai.application.register_model import register_model as register_model_service
from agenith.ai.application.remove_provider_credential import (
    remove_provider_credential as remove_credential_service,
)
from agenith.ai.application.set_workspace_override import (
    remove_workspace_override as remove_override_service,
)
from agenith.ai.application.set_workspace_override import (
    set_workspace_override as set_override_service,
)
from agenith.ai.domain.entities import AiModelCatalogEntry, AiProviderCredential
from agenith.ai.domain.errors import (
    CatalogEntryNotFound,
    InvalidKeyFormat,
    ModelNotEligible,
    NoCredentialForProvider,
    OverrideNotPermitted,
    ProviderCallFailed,
    ProviderCredentialNotFound,
)
from agenith.ai.infrastructure.repository import AiCatalogRepository
from agenith.config import Settings
from agenith.identity.api.dependencies import get_current_session, get_db, get_settings_dep
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

router = APIRouter(tags=["ai"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _forbidden(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": code}})


def _require_org_membership(membership_repo: MembershipRepository, user_id: uuid.UUID, organization_id: uuid.UUID):
    membership = membership_repo.get_organization_membership(user_id, organization_id)
    if membership is None:
        raise _not_found()
    return membership


def _require_org_capability(
    membership_repo: MembershipRepository, user_id: uuid.UUID, organization_id: uuid.UUID, capability: Capability, forbidden_code: str
):
    membership = _require_org_membership(membership_repo, user_id, organization_id)
    if not has_capability("organization", membership.role, capability):
        raise _forbidden(forbidden_code)
    return membership


def _resolve_workspace_organization_id(db: DbSession, workspace_id: uuid.UUID) -> uuid.UUID:
    workspace = WorkspaceRepository(db).get_by_id(workspace_id)
    if workspace is None:
        raise _not_found()
    return workspace.organization_id


def _resolve_project_scope(db: DbSession, project_id: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID]:
    """Returns (workspace_id, organization_id) for a Project, or 404 if it doesn't exist."""
    project = ProjectRepository(db).get_by_id(project_id)
    if project is None:
        raise _not_found()
    organization_id = _resolve_workspace_organization_id(db, project.workspace_id)
    return project.workspace_id, organization_id


def _require_project_membership(membership_repo: MembershipRepository, user_id: uuid.UUID, project_id: uuid.UUID):
    membership = membership_repo.get_project_membership(user_id, project_id)
    if membership is None:
        raise _not_found()
    return membership


class CredentialRequest(BaseModel):
    api_key: str


class CredentialResponse(BaseModel):
    provider: str
    masked_display: str
    configured_by: uuid.UUID
    updated_at: datetime

    @staticmethod
    def from_entity(c: AiProviderCredential) -> CredentialResponse:
        return CredentialResponse(
            provider=c.provider, masked_display=c.masked_display, configured_by=c.configured_by, updated_at=c.updated_at
        )


@router.post("/organizations/{org_id}/ai/providers/{provider}/credential")
def configure_credential_route(
    org_id: uuid.UUID,
    provider: str,
    body: CredentialRequest,
    response: Response,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> CredentialResponse:
    membership_repo = MembershipRepository(db)
    _require_org_capability(
        membership_repo, session.user_id, org_id, Capability.AI_CREDENTIAL_MANAGE, "ai_credential_manage_forbidden"
    )

    try:
        credential, is_new = configure_provider_credential(
            db=db,
            encryption_key=settings.AI_CREDENTIAL_ENCRYPTION_KEY,
            actor_user_id=session.user_id,
            organization_id=org_id,
            provider=provider,
            api_key=body.api_key,
        )
    except InvalidKeyFormat:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "invalid_key_format"}}
        ) from None

    response.status_code = status.HTTP_201_CREATED if is_new else status.HTTP_200_OK
    return CredentialResponse.from_entity(credential)


class ProviderListEntry(BaseModel):
    provider: str
    masked_display: str
    configured_at: datetime
    model_count: int


class ProviderListResponse(BaseModel):
    providers: list[ProviderListEntry]


@router.get("/organizations/{org_id}/ai/providers")
def list_providers_route(
    org_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> ProviderListResponse:
    membership_repo = MembershipRepository(db)
    _require_org_capability(
        membership_repo, session.user_id, org_id, Capability.AI_CATALOG_VIEW, "ai_catalog_view_forbidden"
    )

    repo = AiCatalogRepository(db)
    credentials = repo.list_credentials(org_id)
    entries = [
        ProviderListEntry(
            provider=c.provider,
            masked_display=c.masked_display,
            configured_at=c.created_at,
            model_count=len(repo.list_catalog_by_credential(c.id)),
        )
        for c in credentials
    ]
    return ProviderListResponse(providers=entries)


@router.delete("/organizations/{org_id}/ai/providers/{provider}/credential", status_code=status.HTTP_204_NO_CONTENT)
def remove_credential_route(
    org_id: uuid.UUID,
    provider: str,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> None:
    membership_repo = MembershipRepository(db)
    _require_org_capability(
        membership_repo, session.user_id, org_id, Capability.AI_CREDENTIAL_MANAGE, "ai_credential_manage_forbidden"
    )

    try:
        remove_credential_service(db=db, actor_user_id=session.user_id, organization_id=org_id, provider=provider)
    except ProviderCredentialNotFound:
        raise _not_found() from None


class RegisterModelRequest(BaseModel):
    provider: str
    model_id: str
    capabilities: dict = {}


class CatalogEntryResponse(BaseModel):
    id: uuid.UUID
    provider: str
    model_id: str
    capabilities: dict
    enabled: bool

    @staticmethod
    def from_entity(e: AiModelCatalogEntry, provider: str) -> CatalogEntryResponse:
        return CatalogEntryResponse(
            id=e.id, provider=provider, model_id=e.model_id, capabilities=e.capabilities, enabled=e.enabled
        )


@router.post("/organizations/{org_id}/ai/catalog", status_code=status.HTTP_201_CREATED)
def register_model_route(
    org_id: uuid.UUID,
    body: RegisterModelRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> CatalogEntryResponse:
    membership_repo = MembershipRepository(db)
    _require_org_capability(
        membership_repo, session.user_id, org_id, Capability.AI_CREDENTIAL_MANAGE, "ai_credential_manage_forbidden"
    )

    try:
        entry = register_model_service(
            db=db,
            actor_user_id=session.user_id,
            organization_id=org_id,
            provider=body.provider,
            model_id=body.model_id,
            capabilities=body.capabilities,
        )
    except NoCredentialForProvider:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "no_credential_for_provider"}}
        ) from None

    return CatalogEntryResponse.from_entity(entry, body.provider)


class UpdateCatalogEntryRequest(BaseModel):
    enabled: bool


@router.patch("/organizations/{org_id}/ai/catalog/{entry_id}")
def update_catalog_entry_route(
    org_id: uuid.UUID,
    entry_id: uuid.UUID,
    body: UpdateCatalogEntryRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> CatalogEntryResponse:
    membership_repo = MembershipRepository(db)
    _require_org_capability(
        membership_repo, session.user_id, org_id, Capability.AI_CREDENTIAL_MANAGE, "ai_credential_manage_forbidden"
    )

    try:
        if body.enabled:
            entry = enable_model_service(db=db, actor_user_id=session.user_id, organization_id=org_id, entry_id=entry_id)
        else:
            entry = disable_model_service(db=db, actor_user_id=session.user_id, organization_id=org_id, entry_id=entry_id)
    except CatalogEntryNotFound:
        raise _not_found() from None
    except NoCredentialForProvider:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "no_credential_for_provider"}}
        ) from None

    repo = AiCatalogRepository(db)
    credential = repo.get_credential_by_id(entry.provider_credential_id)
    provider = credential.provider if credential is not None else ""
    return CatalogEntryResponse.from_entity(entry, provider)


class CatalogListResponse(BaseModel):
    entries: list[CatalogEntryResponse]


@router.get("/organizations/{org_id}/ai/catalog")
def list_catalog_route(
    org_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> CatalogListResponse:
    membership_repo = MembershipRepository(db)
    _require_org_capability(
        membership_repo, session.user_id, org_id, Capability.AI_CREDENTIAL_MANAGE, "ai_credential_manage_forbidden"
    )

    repo = AiCatalogRepository(db)
    entries = repo.list_catalog(org_id)
    credentials_by_id = {c.id: c.provider for c in repo.list_credentials(org_id)}
    return CatalogListResponse(
        entries=[
            CatalogEntryResponse.from_entity(e, credentials_by_id.get(e.provider_credential_id, ""))
            for e in entries
        ]
    )


class EffectiveCatalogResponse(BaseModel):
    entries: list[CatalogEntryResponse]


@router.get("/workspaces/{workspace_id}/ai/effective-catalog")
def effective_catalog_route(
    workspace_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> EffectiveCatalogResponse:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_workspace_membership(session.user_id, workspace_id) is None:
        raise _not_found()

    organization_id = _resolve_workspace_organization_id(db, workspace_id)
    entries = get_effective_catalog_service(db=db, workspace_id=workspace_id, organization_id=organization_id)
    repo = AiCatalogRepository(db)
    credentials_by_id = {c.id: c.provider for c in repo.list_credentials(organization_id)}
    return EffectiveCatalogResponse(
        entries=[
            CatalogEntryResponse.from_entity(e, credentials_by_id.get(e.provider_credential_id, ""))
            for e in entries
        ]
    )


class OverridePermissionRequest(BaseModel):
    permitted: bool


class OverridePermissionResponse(BaseModel):
    workspace_id: uuid.UUID
    override_permitted: bool


@router.patch("/workspaces/{workspace_id}/ai/override-permission")
def set_override_permission_route(
    workspace_id: uuid.UUID,
    body: OverridePermissionRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> OverridePermissionResponse:
    organization_id = _resolve_workspace_organization_id(db, workspace_id)
    membership_repo = MembershipRepository(db)
    _require_org_capability(
        membership_repo,
        session.user_id,
        organization_id,
        Capability.AI_CREDENTIAL_MANAGE,
        "ai_credential_manage_forbidden",
    )

    permission = grant_override_permission_service(
        db=db,
        actor_user_id=session.user_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
        permitted=body.permitted,
    )
    return OverridePermissionResponse(
        workspace_id=permission.workspace_id, override_permitted=permission.override_permitted
    )


class OverrideResponse(BaseModel):
    workspace_id: uuid.UUID
    catalog_entry_id: uuid.UUID
    disabled_by: uuid.UUID


def _require_workspace_override_capability(
    membership_repo: MembershipRepository, user_id: uuid.UUID, workspace_id: uuid.UUID
):
    membership = membership_repo.get_workspace_membership(user_id, workspace_id)
    if membership is None:
        raise _not_found()
    if not has_capability("workspace", membership.role, Capability.AI_OVERRIDE_MANAGE):
        raise _forbidden("override_not_permitted")


class ModelPolicyRequest(BaseModel):
    default_entry_id: uuid.UUID
    fallback_entry_id: uuid.UUID | None = None
    agent_overrides: dict[str, uuid.UUID] = {}


class ModelPolicyResponse(BaseModel):
    default_entry_id: uuid.UUID | None
    fallback_entry_id: uuid.UUID | None
    agent_overrides: dict[str, uuid.UUID]


@router.get("/workspaces/{workspace_id}/ai/model-policy")
def get_model_policy_route(
    workspace_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> ModelPolicyResponse:
    """Feature 038 — default/fallback/per-agent model policy for the workspace."""
    from agenith.ai.application.model_policy import get_model_policy

    membership_repo = MembershipRepository(db)
    _require_workspace_override_capability(membership_repo, session.user_id, workspace_id)
    policy = get_model_policy(db, workspace_id)
    return ModelPolicyResponse(
        default_entry_id=policy.default_entry_id,
        fallback_entry_id=policy.fallback_entry_id,
        agent_overrides=policy.agent_overrides,
    )


@router.put("/workspaces/{workspace_id}/ai/model-policy")
def put_model_policy_route(
    workspace_id: uuid.UUID,
    body: ModelPolicyRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> ModelPolicyResponse:
    from agenith.ai.application.model_policy import (
        EntryNotEligible,
        UnknownAgent,
        update_model_policy,
    )

    membership_repo = MembershipRepository(db)
    _require_workspace_override_capability(membership_repo, session.user_id, workspace_id)
    organization_id = _resolve_workspace_organization_id(db, workspace_id)
    try:
        policy = update_model_policy(
            db, session.user_id, workspace_id, organization_id,
            body.default_entry_id, body.fallback_entry_id, body.agent_overrides,
        )
    except EntryNotEligible:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": {"code": "entry_not_eligible"}},
        ) from None
    except UnknownAgent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": {"code": "unknown_agent"}},
        ) from None
    return ModelPolicyResponse(
        default_entry_id=policy.default_entry_id,
        fallback_entry_id=policy.fallback_entry_id,
        agent_overrides=policy.agent_overrides,
    )


@router.put("/workspaces/{workspace_id}/ai/overrides/{catalog_entry_id}", status_code=status.HTTP_201_CREATED)
def set_override_route(
    workspace_id: uuid.UUID,
    catalog_entry_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> OverrideResponse:
    membership_repo = MembershipRepository(db)
    _require_workspace_override_capability(membership_repo, session.user_id, workspace_id)
    organization_id = _resolve_workspace_organization_id(db, workspace_id)

    try:
        override = set_override_service(
            db=db,
            actor_user_id=session.user_id,
            organization_id=organization_id,
            workspace_id=workspace_id,
            catalog_entry_id=catalog_entry_id,
        )
    except OverrideNotPermitted:
        raise _forbidden("override_not_permitted") from None
    except CatalogEntryNotFound:
        raise _not_found() from None

    return OverrideResponse(
        workspace_id=override.workspace_id, catalog_entry_id=override.catalog_entry_id, disabled_by=override.disabled_by
    )


@router.delete("/workspaces/{workspace_id}/ai/overrides/{catalog_entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_override_route(
    workspace_id: uuid.UUID,
    catalog_entry_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> None:
    membership_repo = MembershipRepository(db)
    _require_workspace_override_capability(membership_repo, session.user_id, workspace_id)
    organization_id = _resolve_workspace_organization_id(db, workspace_id)

    try:
        remove_override_service(
            db=db,
            actor_user_id=session.user_id,
            organization_id=organization_id,
            workspace_id=workspace_id,
            catalog_entry_id=catalog_entry_id,
        )
    except OverrideNotPermitted:
        raise _forbidden("override_not_permitted") from None


# --- Feature 011: AI Gateway, Usage & Cost ---
#
# Invocation and usage-query endpoints require only standard Project membership (004's
# capability matrix) — no new AI-specific capability, per contracts/ai-gateway-usage-api.md.
# Pricing metadata management reuses 010's Organization-OWNER-only AI_CREDENTIAL_MANAGE
# capability (the contract applies the identical restriction).


class InvokeRequest(BaseModel):
    provider: str
    model_id: str
    messages: list[dict]
    stream: bool = False


class InvokeResponse(BaseModel):
    content: str
    finish_reason: str
    input_tokens: int | None
    output_tokens: int | None
    usage_record_id: uuid.UUID


@router.post("/projects/{project_id}/ai/invoke")
def invoke_route(
    project_id: uuid.UUID,
    body: InvokeRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
):
    membership_repo = MembershipRepository(db)
    _require_project_membership(membership_repo, session.user_id, project_id)
    workspace_id, organization_id = _resolve_project_scope(db, project_id)

    if body.stream:
        try:
            chunks = list(
                invoke_gateway_stream(
                    db,
                    settings.AI_CREDENTIAL_ENCRYPTION_KEY,
                    session.user_id,
                    organization_id,
                    workspace_id,
                    project_id,
                    body.provider,
                    body.model_id,
                    body.messages,
                )
            )
        except ModelNotEligible:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": "model_not_eligible"}}
            ) from None
        except ProviderCallFailed:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY, detail={"error": {"code": "provider_call_failed"}}
            ) from None

        def _sse():
            for chunk in chunks:
                yield f"data: {json.dumps(chunk)}\n\n"

        return StreamingResponse(_sse(), media_type="text/event-stream")

    try:
        response, usage_record_id = invoke_gateway(
            db,
            settings.AI_CREDENTIAL_ENCRYPTION_KEY,
            session.user_id,
            organization_id,
            workspace_id,
            project_id,
            body.provider,
            body.model_id,
            body.messages,
        )
    except ModelNotEligible:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": "model_not_eligible"}}
        ) from None
    except ProviderCallFailed:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail={"error": {"code": "provider_call_failed"}}
        ) from None

    return InvokeResponse(
        content=response.content,
        finish_reason=response.finish_reason,
        input_tokens=response.input_tokens,
        output_tokens=response.output_tokens,
        usage_record_id=usage_record_id,
    )


class UsageRecordResponse(BaseModel):
    id: uuid.UUID
    provider: str
    model_id: str
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: int
    status: str
    estimated_cost: float | None
    estimated_cost_available: bool
    user_id: uuid.UUID
    created_at: datetime


class UsageListResponse(BaseModel):
    records: list[UsageRecordResponse]


@router.get("/projects/{project_id}/ai/usage")
def list_usage_route(
    project_id: uuid.UUID,
    provider: str | None = None,
    model_id: str | None = None,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> UsageListResponse:
    membership_repo = MembershipRepository(db)
    _require_project_membership(membership_repo, session.user_id, project_id)

    repo = AiCatalogRepository(db)
    records = repo.list_usage_records(project_id=project_id, provider=provider, model_id=model_id)
    return UsageListResponse(
        records=[
            UsageRecordResponse(
                id=r.id,
                provider=r.provider,
                model_id=r.model_id,
                input_tokens=r.input_tokens,
                output_tokens=r.output_tokens,
                latency_ms=r.latency_ms,
                status=r.status,
                estimated_cost=r.estimated_cost,
                estimated_cost_available=r.estimated_cost is not None,
                user_id=r.user_id,
                created_at=r.created_at,
            )
            for r in records
        ]
    )


class DashboardResponse(BaseModel):
    total_by_provider: list[dict]
    total_by_model: list[dict]
    total_by_user: list[dict]
    total_estimated_cost: float
    cost_is_estimate: bool


@router.get("/organizations/{org_id}/ai/usage-dashboard")
def usage_dashboard_route(
    org_id: uuid.UUID,
    scope: str = "organization",
    scope_id: uuid.UUID | None = None,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> DashboardResponse:
    membership_repo = MembershipRepository(db)
    _require_org_membership(membership_repo, session.user_id, org_id)

    workspace_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None
    if scope == "workspace" and scope_id is not None:
        if membership_repo.get_workspace_membership(session.user_id, scope_id) is None:
            raise _not_found()
        workspace_id = scope_id
    elif scope == "project" and scope_id is not None:
        _require_project_membership(membership_repo, session.user_id, scope_id)
        project_id = scope_id

    dashboard = get_usage_dashboard_service(db, org_id, workspace_id=workspace_id, project_id=project_id)
    return DashboardResponse(
        total_by_provider=dashboard["total_by_provider"],
        total_by_model=dashboard["total_by_model"],
        total_by_user=dashboard["total_by_user"],
        total_estimated_cost=dashboard["total_estimated_cost"],
        cost_is_estimate=dashboard["cost_is_estimate"],
    )


class PricingRequest(BaseModel):
    provider: str
    model_id: str
    input_token_rate: float
    output_token_rate: float


class PricingResponse(BaseModel):
    provider: str
    model_id: str
    input_token_rate: float
    output_token_rate: float
    updated_at: datetime


@router.post("/organizations/{org_id}/ai/pricing", status_code=status.HTTP_201_CREATED)
def set_pricing_route(
    org_id: uuid.UUID,
    body: PricingRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> PricingResponse:
    membership_repo = MembershipRepository(db)
    _require_org_capability(
        membership_repo, session.user_id, org_id, Capability.AI_CREDENTIAL_MANAGE, "ai_credential_manage_forbidden"
    )

    pricing = set_pricing_metadata(
        db,
        actor_user_id=session.user_id,
        organization_id=org_id,
        provider=body.provider,
        model_id=body.model_id,
        input_token_rate=body.input_token_rate,
        output_token_rate=body.output_token_rate,
    )
    return PricingResponse(
        provider=pricing.provider,
        model_id=pricing.model_id,
        input_token_rate=pricing.input_token_rate,
        output_token_rate=pricing.output_token_rate,
        updated_at=pricing.updated_at,
    )


class PricingListResponse(BaseModel):
    entries: list[PricingResponse]


@router.get("/organizations/{org_id}/ai/pricing")
def list_pricing_route(
    org_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> PricingListResponse:
    membership_repo = MembershipRepository(db)
    _require_org_capability(
        membership_repo, session.user_id, org_id, Capability.AI_CREDENTIAL_MANAGE, "ai_credential_manage_forbidden"
    )

    entries = list_pricing_metadata(db, org_id)
    return PricingListResponse(
        entries=[
            PricingResponse(
                provider=p.provider,
                model_id=p.model_id,
                input_token_rate=p.input_token_rate,
                output_token_rate=p.output_token_rate,
                updated_at=p.updated_at,
            )
            for p in entries
        ]
    )
