from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import and_
from sqlalchemy.orm import Session as DbSession

from agenith.ai.domain.entities import (
    AiModelCatalogEntry,
    AiPricingMetadata,
    AiProviderCredential,
    AiUsageRecord,
    AiWorkspaceModelOverride,
    WorkspaceOverridePermission,
)
from agenith.ai.infrastructure.models import (
    AiModelCatalogEntryModel,
    AiPricingMetadataModel,
    AiProviderCredentialModel,
    AiUsageRecordModel,
    AiWorkspaceModelOverrideModel,
    AiWorkspaceOverridePermissionModel,
)


def _credential_to_entity(m: AiProviderCredentialModel) -> AiProviderCredential:
    return AiProviderCredential(
        id=m.id,
        organization_id=m.organization_id,
        provider=m.provider,
        encrypted_value=m.encrypted_value,
        masked_display=m.masked_display,
        configured_by=m.configured_by,
        created_at=m.created_at,
        updated_at=m.updated_at,
        removed_at=m.removed_at,
    )


def _catalog_entry_to_entity(m: AiModelCatalogEntryModel) -> AiModelCatalogEntry:
    return AiModelCatalogEntry(
        id=m.id,
        organization_id=m.organization_id,
        provider_credential_id=m.provider_credential_id,
        model_id=m.model_id,
        capabilities=m.capabilities,
        enabled=m.enabled,
        registered_by=m.registered_by,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


def _override_to_entity(m: AiWorkspaceModelOverrideModel) -> AiWorkspaceModelOverride:
    return AiWorkspaceModelOverride(
        id=m.id,
        workspace_id=m.workspace_id,
        catalog_entry_id=m.catalog_entry_id,
        disabled_by=m.disabled_by,
        created_at=m.created_at,
    )


def _permission_to_entity(m: AiWorkspaceOverridePermissionModel) -> WorkspaceOverridePermission:
    return WorkspaceOverridePermission(
        workspace_id=m.workspace_id,
        override_permitted=m.override_permitted,
        granted_by=m.granted_by,
        granted_at=m.granted_at,
    )


def _usage_record_to_entity(m: AiUsageRecordModel) -> AiUsageRecord:
    return AiUsageRecord(
        id=m.id,
        organization_id=m.organization_id,
        workspace_id=m.workspace_id,
        project_id=m.project_id,
        user_id=m.user_id,
        provider=m.provider,
        model_id=m.model_id,
        input_tokens=m.input_tokens,
        output_tokens=m.output_tokens,
        latency_ms=m.latency_ms,
        status=m.status,
        error_code=m.error_code,
        estimated_cost=float(m.estimated_cost) if m.estimated_cost is not None else None,
        agent_id=m.agent_id,
        skill_id=m.skill_id,
        run_id=m.run_id,
        created_at=m.created_at,
    )


def _pricing_to_entity(m: AiPricingMetadataModel) -> AiPricingMetadata:
    return AiPricingMetadata(
        id=m.id,
        organization_id=m.organization_id,
        provider=m.provider,
        model_id=m.model_id,
        input_token_rate=float(m.input_token_rate),
        output_token_rate=float(m.output_token_rate),
        set_by=m.set_by,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


class AiCatalogRepository:
    def __init__(self, db: DbSession) -> None:
        self.db = db

    # --- AiProviderCredential ---

    def get_credential_by_provider(
        self, organization_id: uuid.UUID, provider: str
    ) -> AiProviderCredential | None:
        m = (
            self.db.query(AiProviderCredentialModel)
            .filter(
                and_(
                    AiProviderCredentialModel.organization_id == organization_id,
                    AiProviderCredentialModel.provider == provider,
                    AiProviderCredentialModel.removed_at.is_(None),
                )
            )
            .first()
        )
        return _credential_to_entity(m) if m is not None else None

    def get_credential_by_id(self, credential_id: uuid.UUID) -> AiProviderCredential | None:
        m = self.db.get(AiProviderCredentialModel, credential_id)
        if m is None or m.removed_at is not None:
            return None
        return _credential_to_entity(m)

    def list_credentials(self, organization_id: uuid.UUID) -> list[AiProviderCredential]:
        rows = (
            self.db.query(AiProviderCredentialModel)
            .filter(
                and_(
                    AiProviderCredentialModel.organization_id == organization_id,
                    AiProviderCredentialModel.removed_at.is_(None),
                )
            )
            .order_by(AiProviderCredentialModel.provider)
            .all()
        )
        return [_credential_to_entity(m) for m in rows]

    def upsert_credential(
        self,
        organization_id: uuid.UUID,
        provider: str,
        encrypted_value: bytes,
        masked_display: str,
        configured_by: uuid.UUID,
    ) -> AiProviderCredential:
        """Insert, or update in place — including reviving a previously-removed row.

        A prior DELETE only soft-removes (removed_at set) to preserve the FK from any
        catalog entries still pointing at it (FR-010: disable, never delete, dependents).
        Re-configuring the same (organization, provider) must revive that same row rather
        than violate the (organization_id, provider) unique constraint with a new insert.
        """
        existing = (
            self.db.query(AiProviderCredentialModel)
            .filter(
                and_(
                    AiProviderCredentialModel.organization_id == organization_id,
                    AiProviderCredentialModel.provider == provider,
                )
            )
            .first()
        )
        now = datetime.now(UTC)
        if existing is not None:
            existing.encrypted_value = encrypted_value
            existing.masked_display = masked_display
            existing.configured_by = configured_by
            existing.updated_at = now
            existing.removed_at = None
            self.db.flush()
            return _credential_to_entity(existing)

        model = AiProviderCredentialModel(
            id=uuid.uuid4(),
            organization_id=organization_id,
            provider=provider,
            encrypted_value=encrypted_value,
            masked_display=masked_display,
            configured_by=configured_by,
        )
        self.db.add(model)
        self.db.flush()
        return _credential_to_entity(model)

    def delete_credential(self, credential_id: uuid.UUID) -> None:
        """Soft-remove (never physically delete — catalog entries retain their FK, FR-010)."""
        model = self.db.get(AiProviderCredentialModel, credential_id)
        if model is not None:
            model.removed_at = datetime.now(UTC)
            self.db.flush()

    # --- AiModelCatalogEntry ---

    def create_catalog_entry(
        self,
        organization_id: uuid.UUID,
        provider_credential_id: uuid.UUID,
        model_id: str,
        capabilities: dict,
        registered_by: uuid.UUID,
    ) -> AiModelCatalogEntry:
        model = AiModelCatalogEntryModel(
            id=uuid.uuid4(),
            organization_id=organization_id,
            provider_credential_id=provider_credential_id,
            model_id=model_id,
            capabilities=capabilities,
            enabled=False,
            registered_by=registered_by,
        )
        self.db.add(model)
        self.db.flush()
        return _catalog_entry_to_entity(model)

    def get_catalog_entry(self, entry_id: uuid.UUID) -> AiModelCatalogEntry | None:
        m = self.db.get(AiModelCatalogEntryModel, entry_id)
        return _catalog_entry_to_entity(m) if m is not None else None

    def list_catalog(self, organization_id: uuid.UUID) -> list[AiModelCatalogEntry]:
        rows = (
            self.db.query(AiModelCatalogEntryModel)
            .filter(AiModelCatalogEntryModel.organization_id == organization_id)
            .order_by(AiModelCatalogEntryModel.created_at)
            .all()
        )
        return [_catalog_entry_to_entity(m) for m in rows]

    def list_catalog_by_credential(self, provider_credential_id: uuid.UUID) -> list[AiModelCatalogEntry]:
        rows = (
            self.db.query(AiModelCatalogEntryModel)
            .filter(AiModelCatalogEntryModel.provider_credential_id == provider_credential_id)
            .all()
        )
        return [_catalog_entry_to_entity(m) for m in rows]

    def set_catalog_entry_enabled(self, entry_id: uuid.UUID, enabled: bool) -> AiModelCatalogEntry | None:
        model = self.db.get(AiModelCatalogEntryModel, entry_id)
        if model is None:
            return None
        model.enabled = enabled
        model.updated_at = datetime.now(UTC)
        self.db.flush()
        return _catalog_entry_to_entity(model)

    def disable_all_for_credential(self, provider_credential_id: uuid.UUID) -> None:
        (
            self.db.query(AiModelCatalogEntryModel)
            .filter(AiModelCatalogEntryModel.provider_credential_id == provider_credential_id)
            .update({"enabled": False, "updated_at": datetime.now(UTC)})
        )
        self.db.flush()

    def get_effective_catalog(self, workspace_id: uuid.UUID, organization_id: uuid.UUID) -> list[AiModelCatalogEntry]:
        """Organization-enabled entries MINUS this Workspace's narrowed-off entries (data-model.md)."""
        overridden_ids = {
            row.catalog_entry_id
            for row in self.db.query(AiWorkspaceModelOverrideModel)
            .filter(AiWorkspaceModelOverrideModel.workspace_id == workspace_id)
            .all()
        }
        rows = (
            self.db.query(AiModelCatalogEntryModel)
            .filter(
                and_(
                    AiModelCatalogEntryModel.organization_id == organization_id,
                    AiModelCatalogEntryModel.enabled.is_(True),
                )
            )
            .all()
        )
        return [_catalog_entry_to_entity(m) for m in rows if m.id not in overridden_ids]

    # --- AiWorkspaceModelOverride ---

    def get_override(
        self, workspace_id: uuid.UUID, catalog_entry_id: uuid.UUID
    ) -> AiWorkspaceModelOverride | None:
        m = (
            self.db.query(AiWorkspaceModelOverrideModel)
            .filter(
                and_(
                    AiWorkspaceModelOverrideModel.workspace_id == workspace_id,
                    AiWorkspaceModelOverrideModel.catalog_entry_id == catalog_entry_id,
                )
            )
            .first()
        )
        return _override_to_entity(m) if m is not None else None

    def set_override(
        self, workspace_id: uuid.UUID, catalog_entry_id: uuid.UUID, disabled_by: uuid.UUID
    ) -> AiWorkspaceModelOverride:
        existing = (
            self.db.query(AiWorkspaceModelOverrideModel)
            .filter(
                and_(
                    AiWorkspaceModelOverrideModel.workspace_id == workspace_id,
                    AiWorkspaceModelOverrideModel.catalog_entry_id == catalog_entry_id,
                )
            )
            .first()
        )
        if existing is not None:
            return _override_to_entity(existing)
        model = AiWorkspaceModelOverrideModel(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            catalog_entry_id=catalog_entry_id,
            disabled_by=disabled_by,
        )
        self.db.add(model)
        self.db.flush()
        return _override_to_entity(model)

    def remove_override(self, workspace_id: uuid.UUID, catalog_entry_id: uuid.UUID) -> None:
        existing = (
            self.db.query(AiWorkspaceModelOverrideModel)
            .filter(
                and_(
                    AiWorkspaceModelOverrideModel.workspace_id == workspace_id,
                    AiWorkspaceModelOverrideModel.catalog_entry_id == catalog_entry_id,
                )
            )
            .first()
        )
        if existing is not None:
            self.db.delete(existing)
            self.db.flush()

    # --- WorkspaceOverridePermission ---

    def get_override_permission(self, workspace_id: uuid.UUID) -> WorkspaceOverridePermission | None:
        m = self.db.get(AiWorkspaceOverridePermissionModel, workspace_id)
        return _permission_to_entity(m) if m is not None else None

    def set_override_permission(
        self, workspace_id: uuid.UUID, permitted: bool, granted_by: uuid.UUID
    ) -> WorkspaceOverridePermission:
        model = self.db.get(AiWorkspaceOverridePermissionModel, workspace_id)
        now = datetime.now(UTC)
        if model is None:
            model = AiWorkspaceOverridePermissionModel(
                workspace_id=workspace_id,
                override_permitted=permitted,
                granted_by=granted_by,
                granted_at=now if permitted else None,
            )
            self.db.add(model)
        else:
            model.override_permitted = permitted
            model.granted_by = granted_by
            if permitted:
                model.granted_at = now
        self.db.flush()
        return _permission_to_entity(model)

    # --- AiUsageRecord (immutable — no update method, FR-014) ---

    def create_usage_record(
        self,
        organization_id: uuid.UUID,
        workspace_id: uuid.UUID,
        project_id: uuid.UUID | None,
        user_id: uuid.UUID,
        provider: str,
        model_id: str,
        input_tokens: int | None,
        output_tokens: int | None,
        latency_ms: int,
        status: str,
        error_code: str | None,
        estimated_cost: float | None,
    ) -> AiUsageRecord:
        model = AiUsageRecordModel(
            id=uuid.uuid4(),
            organization_id=organization_id,
            workspace_id=workspace_id,
            project_id=project_id,
            user_id=user_id,
            provider=provider,
            model_id=model_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            status=status,
            error_code=error_code,
            estimated_cost=estimated_cost,
        )
        self.db.add(model)
        self.db.flush()
        return _usage_record_to_entity(model)

    def get_usage_record(self, usage_record_id: uuid.UUID) -> AiUsageRecord | None:
        m = self.db.get(AiUsageRecordModel, usage_record_id)
        return _usage_record_to_entity(m) if m is not None else None

    def list_usage_records(
        self,
        *,
        organization_id: uuid.UUID | None = None,
        workspace_id: uuid.UUID | None = None,
        project_id: uuid.UUID | None = None,
        provider: str | None = None,
        model_id: str | None = None,
    ) -> list[AiUsageRecord]:
        query = self.db.query(AiUsageRecordModel)
        if organization_id is not None:
            query = query.filter(AiUsageRecordModel.organization_id == organization_id)
        if workspace_id is not None:
            query = query.filter(AiUsageRecordModel.workspace_id == workspace_id)
        if project_id is not None:
            query = query.filter(AiUsageRecordModel.project_id == project_id)
        if provider is not None:
            query = query.filter(AiUsageRecordModel.provider == provider)
        if model_id is not None:
            query = query.filter(AiUsageRecordModel.model_id == model_id)
        rows = query.order_by(AiUsageRecordModel.created_at).all()
        return [_usage_record_to_entity(m) for m in rows]

    # --- AiPricingMetadata ---

    def get_pricing(self, organization_id: uuid.UUID, provider: str, model_id: str) -> AiPricingMetadata | None:
        m = (
            self.db.query(AiPricingMetadataModel)
            .filter(
                and_(
                    AiPricingMetadataModel.organization_id == organization_id,
                    AiPricingMetadataModel.provider == provider,
                    AiPricingMetadataModel.model_id == model_id,
                )
            )
            .first()
        )
        return _pricing_to_entity(m) if m is not None else None

    def list_pricing(self, organization_id: uuid.UUID) -> list[AiPricingMetadata]:
        rows = (
            self.db.query(AiPricingMetadataModel)
            .filter(AiPricingMetadataModel.organization_id == organization_id)
            .order_by(AiPricingMetadataModel.provider, AiPricingMetadataModel.model_id)
            .all()
        )
        return [_pricing_to_entity(m) for m in rows]

    def upsert_pricing(
        self,
        organization_id: uuid.UUID,
        provider: str,
        model_id: str,
        input_token_rate: float,
        output_token_rate: float,
        set_by: uuid.UUID,
    ) -> AiPricingMetadata:
        """Update in place — does NOT alter any existing AiUsageRecord.estimated_cost (FR-011)."""
        existing = (
            self.db.query(AiPricingMetadataModel)
            .filter(
                and_(
                    AiPricingMetadataModel.organization_id == organization_id,
                    AiPricingMetadataModel.provider == provider,
                    AiPricingMetadataModel.model_id == model_id,
                )
            )
            .first()
        )
        if existing is not None:
            existing.input_token_rate = input_token_rate
            existing.output_token_rate = output_token_rate
            existing.set_by = set_by
            existing.updated_at = datetime.now(UTC)
            self.db.flush()
            return _pricing_to_entity(existing)

        model = AiPricingMetadataModel(
            id=uuid.uuid4(),
            organization_id=organization_id,
            provider=provider,
            model_id=model_id,
            input_token_rate=input_token_rate,
            output_token_rate=output_token_rate,
            set_by=set_by,
        )
        self.db.add(model)
        self.db.flush()
        return _pricing_to_entity(model)
