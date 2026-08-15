from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.agents.domain.entities import (
    AgentEnablement,
    AgentRun,
    Artifact,
    MemoryAccessGrant,
    MemoryRecord,
    MemoryRetentionPolicy,
    RunStatus,
    Step,
    StepKind,
    StepStatus,
)
from agenith.agents.infrastructure.models import (
    AgentEnablementModel,
    AgentRunModel,
    ArtifactModel,
    MemoryAccessGrantModel,
    MemoryAccessLogModel,
    MemoryRecordModel,
    MemoryRetentionPolicyModel,
    StepModel,
)


class AgentRepository:
    def __init__(self, db: DbSession):
        self.db = db

    # --- Enablement ---

    def get_enablement(self, project_id: uuid.UUID, agent_id: str) -> AgentEnablement | None:
        model = self.db.execute(
            select(AgentEnablementModel).where(
                AgentEnablementModel.project_id == project_id, AgentEnablementModel.agent_id == agent_id
            )
        ).scalar_one_or_none()
        return self._enablement_to_entity(model) if model else None

    def list_enablements_for_project(self, project_id: uuid.UUID) -> list[AgentEnablement]:
        models = self.db.execute(
            select(AgentEnablementModel).where(AgentEnablementModel.project_id == project_id)
        ).scalars().all()
        return [self._enablement_to_entity(m) for m in models]

    def is_enabled(self, project_id: uuid.UUID, agent_id: str) -> bool:
        enablement = self.get_enablement(project_id, agent_id)
        return enablement is not None and enablement.enabled

    def upsert_enablement(
        self, project_id: uuid.UUID, agent_id: str, enabled: bool, actor_user_id: uuid.UUID
    ) -> AgentEnablement:
        model = self.db.execute(
            select(AgentEnablementModel).where(
                AgentEnablementModel.project_id == project_id, AgentEnablementModel.agent_id == agent_id
            )
        ).scalar_one_or_none()
        if model is None:
            model = AgentEnablementModel(
                id=uuid.uuid4(),
                project_id=project_id,
                agent_id=agent_id,
                enabled=enabled,
                enabled_by=actor_user_id,
                updated_at=datetime.now(UTC),
            )
            self.db.add(model)
        else:
            model.enabled = enabled
            model.enabled_by = actor_user_id
            model.updated_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(model)
        return self._enablement_to_entity(model)

    # --- Runs ---

    def create_run(
        self,
        project_id: uuid.UUID,
        requested_by: uuid.UUID,
        agent_id: str,
        skill_id: str | None,
        request_content: str,
        context_summary: str | None,
        model_provider: str | None = None,
        model_id: str | None = None,
    ) -> AgentRun:
        model = AgentRunModel(
            id=uuid.uuid4(),
            project_id=project_id,
            requested_by=requested_by,
            agent_id=agent_id,
            skill_id=skill_id,
            model_provider=model_provider,
            model_id=model_id,
            request_content=request_content,
            status=RunStatus.IN_PROGRESS.value,
            context_summary=context_summary,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._run_to_entity(model)

    def complete_run(
        self, run_id: uuid.UUID, status: RunStatus, final_outcome_summary: str | None
    ) -> AgentRun:
        model = self.db.get(AgentRunModel, run_id)
        assert model is not None
        model.status = status.value
        model.final_outcome_summary = final_outcome_summary
        model.completed_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(model)
        return self._run_to_entity(model)

    def get_run_by_id(self, run_id: uuid.UUID) -> AgentRun | None:
        model = self.db.get(AgentRunModel, run_id)
        return self._run_to_entity(model) if model else None

    def list_runs_for_project(self, project_id: uuid.UUID) -> list[AgentRun]:
        models = self.db.execute(
            select(AgentRunModel).where(AgentRunModel.project_id == project_id).order_by(AgentRunModel.created_at)
        ).scalars().all()
        return [self._run_to_entity(m) for m in models]

    # --- Steps ---

    def add_step(
        self,
        run_id: uuid.UUID,
        sequence: int,
        kind: StepKind,
        description: str,
        status: StepStatus,
        usage_record_id: uuid.UUID | None = None,
    ) -> Step:
        model = StepModel(
            id=uuid.uuid4(),
            run_id=run_id,
            sequence=sequence,
            kind=kind.value,
            description=description,
            status=status.value,
            usage_record_id=usage_record_id,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._step_to_entity(model)

    def list_steps_for_run(self, run_id: uuid.UUID) -> list[Step]:
        models = self.db.execute(
            select(StepModel).where(StepModel.run_id == run_id).order_by(StepModel.sequence)
        ).scalars().all()
        return [self._step_to_entity(m) for m in models]

    # --- Artifacts ---

    def add_artifact(self, step_id: uuid.UUID, kind: str, content: str) -> Artifact:
        model = ArtifactModel(
            id=uuid.uuid4(), step_id=step_id, kind=kind, content=content, created_at=datetime.now(UTC)
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._artifact_to_entity(model)

    def list_artifacts_for_steps(self, step_ids: list[uuid.UUID]) -> list[Artifact]:
        if not step_ids:
            return []
        models = self.db.execute(
            select(ArtifactModel).where(ArtifactModel.step_id.in_(step_ids)).order_by(ArtifactModel.created_at)
        ).scalars().all()
        return [self._artifact_to_entity(m) for m in models]

    def update_run_context_summary(self, run_id: uuid.UUID, context_summary: str | None) -> AgentRun:
        """Feature 014: the run's context is built (and its memory-read Step logged) only after
        the run itself exists, so this updates the run row after `create_run` rather than passing
        context_summary at creation time."""
        model = self.db.get(AgentRunModel, run_id)
        assert model is not None
        model.context_summary = context_summary
        self.db.commit()
        self.db.refresh(model)
        return self._run_to_entity(model)

    # --- Memory (feature 014) ---
    #
    # Structural isolation (research.md Decision 1, FR-005): exactly two read methods.
    # `get_project_memory` takes only the calling Project's own id — no other-Project parameter
    # exists. `get_granted_cross_project_memory` is the ONLY cross-project path and internally
    # requires an active MemoryAccessGrant row before returning anything. Both funnel through the
    # single shared `_visible_memory_for_project` filter (T034) so retention/deletion enforcement
    # can never drift out of sync between the two call sites.

    def write_memory_record(
        self,
        project_id: uuid.UUID,
        content: str,
        source_run_id: uuid.UUID | None = None,
        source_agent_id: str | None = None,
    ) -> MemoryRecord:
        """No parameter here can target a Project other than `project_id` (FR-013) — there is no
        cross-project write path, structurally, not just by convention."""
        model = MemoryRecordModel(
            id=uuid.uuid4(),
            project_id=project_id,
            content=content,
            source_run_id=source_run_id,
            source_agent_id=source_agent_id,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._memory_record_to_entity(model)

    def get_project_memory(self, project_id: uuid.UUID) -> list[MemoryRecord]:
        return self._visible_memory_for_project(project_id)

    def get_granted_cross_project_memory(
        self,
        target_project_id: uuid.UUID,
        source_project_id: uuid.UUID,
        accessed_by_run_id: uuid.UUID | None = None,
    ) -> list[MemoryRecord]:
        grant = self.get_active_grant(source_project_id, target_project_id)
        if grant is None:
            return []

        records = self._visible_memory_for_project(source_project_id)

        log_model = MemoryAccessLogModel(
            id=uuid.uuid4(), grant_id=grant.id, accessed_by_run_id=accessed_by_run_id, accessed_at=datetime.now(UTC)
        )
        self.db.add(log_model)
        self.db.commit()
        return records

    def _visible_memory_for_project(self, project_id: uuid.UUID) -> list[MemoryRecord]:
        """The single shared filter (T034): excludes soft-deleted rows and rows past the
        Project's retention window, if one is configured. Both public read methods call only
        this — there is no second, independently-maintained filtering path to drift out of sync.
        """
        policy = self.get_retention_policy(project_id)
        window_days = policy.window_days if policy is not None else None

        query = select(MemoryRecordModel).where(
            MemoryRecordModel.project_id == project_id, MemoryRecordModel.deleted_at.is_(None)
        )
        if window_days is not None:
            cutoff = datetime.now(UTC) - timedelta(days=window_days)
            query = query.where(MemoryRecordModel.created_at >= cutoff)

        models = self.db.execute(query.order_by(MemoryRecordModel.created_at)).scalars().all()
        return [self._memory_record_to_entity(m) for m in models]

    def delete_memory_record(self, record_id: uuid.UUID) -> MemoryRecord:
        model = self.db.get(MemoryRecordModel, record_id)
        assert model is not None
        model.deleted_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(model)
        return self._memory_record_to_entity(model)

    def get_memory_record_by_id(self, record_id: uuid.UUID) -> MemoryRecord | None:
        model = self.db.get(MemoryRecordModel, record_id)
        return self._memory_record_to_entity(model) if model else None

    # --- Memory access grants (feature 014) ---

    def create_grant(
        self, source_project_id: uuid.UUID, target_project_id: uuid.UUID, granted_by: uuid.UUID, reason: str
    ) -> MemoryAccessGrant:
        model = MemoryAccessGrantModel(
            id=uuid.uuid4(),
            source_project_id=source_project_id,
            target_project_id=target_project_id,
            granted_by=granted_by,
            reason=reason,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._grant_to_entity(model)

    def revoke_grant(self, grant_id: uuid.UUID, revoked_by: uuid.UUID) -> MemoryAccessGrant:
        model = self.db.get(MemoryAccessGrantModel, grant_id)
        assert model is not None
        model.revoked_at = datetime.now(UTC)
        model.revoked_by = revoked_by
        self.db.commit()
        self.db.refresh(model)
        return self._grant_to_entity(model)

    def get_grant_by_id(self, grant_id: uuid.UUID) -> MemoryAccessGrant | None:
        model = self.db.get(MemoryAccessGrantModel, grant_id)
        return self._grant_to_entity(model) if model else None

    def get_active_grant(
        self, source_project_id: uuid.UUID, target_project_id: uuid.UUID
    ) -> MemoryAccessGrant | None:
        model = self.db.execute(
            select(MemoryAccessGrantModel).where(
                MemoryAccessGrantModel.source_project_id == source_project_id,
                MemoryAccessGrantModel.target_project_id == target_project_id,
                MemoryAccessGrantModel.revoked_at.is_(None),
            )
        ).scalar_one_or_none()
        return self._grant_to_entity(model) if model else None

    def list_grants_for_project(self, project_id: uuid.UUID) -> list[MemoryAccessGrant]:
        models = self.db.execute(
            select(MemoryAccessGrantModel)
            .where(
                (MemoryAccessGrantModel.source_project_id == project_id)
                | (MemoryAccessGrantModel.target_project_id == project_id)
            )
            .order_by(MemoryAccessGrantModel.created_at)
        ).scalars().all()
        return [self._grant_to_entity(m) for m in models]

    # --- Memory retention policy (feature 014) ---

    def get_retention_policy(self, project_id: uuid.UUID) -> MemoryRetentionPolicy | None:
        model = self.db.get(MemoryRetentionPolicyModel, project_id)
        return self._retention_policy_to_entity(model) if model else None

    def set_retention_policy(
        self, project_id: uuid.UUID, window_days: int | None, set_by: uuid.UUID
    ) -> MemoryRetentionPolicy:
        model = self.db.get(MemoryRetentionPolicyModel, project_id)
        if model is None:
            model = MemoryRetentionPolicyModel(
                project_id=project_id, window_days=window_days, set_by=set_by, updated_at=datetime.now(UTC)
            )
            self.db.add(model)
        else:
            model.window_days = window_days
            model.set_by = set_by
            model.updated_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(model)
        return self._retention_policy_to_entity(model)

    # --- Mapping helpers ---

    @staticmethod
    def _enablement_to_entity(m: AgentEnablementModel) -> AgentEnablement:
        return AgentEnablement(
            id=m.id,
            project_id=m.project_id,
            agent_id=m.agent_id,
            enabled=m.enabled,
            enabled_by=m.enabled_by,
            updated_at=m.updated_at,
        )

    @staticmethod
    def _run_to_entity(m: AgentRunModel) -> AgentRun:
        return AgentRun(
            id=m.id,
            project_id=m.project_id,
            requested_by=m.requested_by,
            agent_id=m.agent_id,
            skill_id=m.skill_id,
            model_provider=m.model_provider,
            model_id=m.model_id,
            request_content=m.request_content,
            status=RunStatus(m.status),
            context_summary=m.context_summary,
            final_outcome_summary=m.final_outcome_summary,
            created_at=m.created_at,
            completed_at=m.completed_at,
        )

    @staticmethod
    def _step_to_entity(m: StepModel) -> Step:
        return Step(
            id=m.id,
            run_id=m.run_id,
            sequence=m.sequence,
            kind=StepKind(m.kind),
            description=m.description,
            status=StepStatus(m.status),
            usage_record_id=m.usage_record_id,
            created_at=m.created_at,
        )

    @staticmethod
    def _artifact_to_entity(m: ArtifactModel) -> Artifact:
        return Artifact(id=m.id, step_id=m.step_id, kind=m.kind, content=m.content, created_at=m.created_at)

    @staticmethod
    def _memory_record_to_entity(m: MemoryRecordModel) -> MemoryRecord:
        return MemoryRecord(
            id=m.id,
            project_id=m.project_id,
            content=m.content,
            source_run_id=m.source_run_id,
            source_agent_id=m.source_agent_id,
            created_at=m.created_at,
            deleted_at=m.deleted_at,
        )

    @staticmethod
    def _grant_to_entity(m: MemoryAccessGrantModel) -> MemoryAccessGrant:
        return MemoryAccessGrant(
            id=m.id,
            source_project_id=m.source_project_id,
            target_project_id=m.target_project_id,
            granted_by=m.granted_by,
            reason=m.reason,
            created_at=m.created_at,
            revoked_at=m.revoked_at,
            revoked_by=m.revoked_by,
        )

    @staticmethod
    def _retention_policy_to_entity(m: MemoryRetentionPolicyModel) -> MemoryRetentionPolicy:
        return MemoryRetentionPolicy(
            project_id=m.project_id, window_days=m.window_days, set_by=m.set_by, updated_at=m.updated_at
        )
