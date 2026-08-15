from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.approvals.domain.entities import (
    ApprovalDecision,
    ApprovalPolicy,
    ApprovalRequest,
    AutonomyLevel,
    DecisionType,
    RequestStatus,
    RiskClass,
    ScopeType,
)
from agenith.approvals.infrastructure.models import (
    ApprovalDecisionModel,
    ApprovalPolicyModel,
    ApprovalRequestModel,
)


class ApprovalRepository:
    def __init__(self, db: DbSession):
        self.db = db

    # --- Policy ---

    def get_policy(
        self, scope_type: ScopeType, scope_id: uuid.UUID, risk_class: RiskClass
    ) -> ApprovalPolicy | None:
        model = self.db.execute(
            select(ApprovalPolicyModel).where(
                ApprovalPolicyModel.scope_type == scope_type.value,
                ApprovalPolicyModel.scope_id == scope_id,
                ApprovalPolicyModel.risk_class == risk_class.value,
            )
        ).scalar_one_or_none()
        return self._policy_to_entity(model) if model else None

    def list_policies_for_scope(self, scope_type: ScopeType, scope_id: uuid.UUID) -> list[ApprovalPolicy]:
        models = self.db.execute(
            select(ApprovalPolicyModel).where(
                ApprovalPolicyModel.scope_type == scope_type.value,
                ApprovalPolicyModel.scope_id == scope_id,
            )
        ).scalars().all()
        return [self._policy_to_entity(m) for m in models]

    def upsert_policy(
        self,
        scope_type: ScopeType,
        scope_id: uuid.UUID,
        risk_class: RiskClass,
        autonomy_level: AutonomyLevel,
        set_by: uuid.UUID,
    ) -> ApprovalPolicy:
        model = self.db.execute(
            select(ApprovalPolicyModel).where(
                ApprovalPolicyModel.scope_type == scope_type.value,
                ApprovalPolicyModel.scope_id == scope_id,
                ApprovalPolicyModel.risk_class == risk_class.value,
            )
        ).scalar_one_or_none()
        if model is None:
            model = ApprovalPolicyModel(
                id=uuid.uuid4(),
                scope_type=scope_type.value,
                scope_id=scope_id,
                risk_class=risk_class.value,
                autonomy_level=autonomy_level.value,
                set_by=set_by,
                updated_at=datetime.now(UTC),
            )
            self.db.add(model)
        else:
            model.autonomy_level = autonomy_level.value
            model.set_by = set_by
            model.updated_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(model)
        return self._policy_to_entity(model)

    # --- Requests ---

    def create_request(
        self,
        project_id: uuid.UUID,
        risk_class: RiskClass,
        action_context: dict,
        initiating_actor_id: uuid.UUID,
    ) -> ApprovalRequest:
        model = ApprovalRequestModel(
            id=uuid.uuid4(),
            project_id=project_id,
            risk_class=risk_class.value,
            action_context=action_context,
            initiating_actor_id=initiating_actor_id,
            status=RequestStatus.PENDING.value,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._request_to_entity(model)

    def get_request_by_id(self, request_id: uuid.UUID) -> ApprovalRequest | None:
        model = self.db.get(ApprovalRequestModel, request_id)
        return self._request_to_entity(model) if model else None

    def list_requests_for_project(self, project_id: uuid.UUID) -> list[ApprovalRequest]:
        models = self.db.execute(
            select(ApprovalRequestModel)
            .where(ApprovalRequestModel.project_id == project_id)
            .order_by(ApprovalRequestModel.created_at)
        ).scalars().all()
        return [self._request_to_entity(m) for m in models]

    def update_request_status(self, request_id: uuid.UUID, status: RequestStatus) -> ApprovalRequest:
        model = self.db.get(ApprovalRequestModel, request_id)
        assert model is not None
        model.status = status.value
        model.resolved_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(model)
        return self._request_to_entity(model)

    # --- Decisions ---

    def add_decision(
        self,
        request_id: uuid.UUID,
        approver_id: uuid.UUID,
        decision: DecisionType,
        rationale: str,
    ) -> ApprovalDecision:
        model = ApprovalDecisionModel(
            id=uuid.uuid4(),
            request_id=request_id,
            approver_id=approver_id,
            decision=decision.value,
            rationale=rationale,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._decision_to_entity(model)

    def list_decisions_for_request(self, request_id: uuid.UUID) -> list[ApprovalDecision]:
        models = self.db.execute(
            select(ApprovalDecisionModel)
            .where(ApprovalDecisionModel.request_id == request_id)
            .order_by(ApprovalDecisionModel.created_at)
        ).scalars().all()
        return [self._decision_to_entity(m) for m in models]

    # --- Mapping helpers ---

    @staticmethod
    def _policy_to_entity(m: ApprovalPolicyModel) -> ApprovalPolicy:
        return ApprovalPolicy(
            id=m.id,
            scope_type=ScopeType(m.scope_type),
            scope_id=m.scope_id,
            risk_class=RiskClass(m.risk_class),
            autonomy_level=AutonomyLevel(m.autonomy_level),
            set_by=m.set_by,
            updated_at=m.updated_at,
        )

    @staticmethod
    def _request_to_entity(m: ApprovalRequestModel) -> ApprovalRequest:
        return ApprovalRequest(
            id=m.id,
            project_id=m.project_id,
            risk_class=RiskClass(m.risk_class),
            action_context=m.action_context,
            initiating_actor_id=m.initiating_actor_id,
            status=RequestStatus(m.status),
            created_at=m.created_at,
            resolved_at=m.resolved_at,
        )

    @staticmethod
    def _decision_to_entity(m: ApprovalDecisionModel) -> ApprovalDecision:
        return ApprovalDecision(
            id=m.id,
            request_id=m.request_id,
            approver_id=m.approver_id,
            decision=DecisionType(m.decision),
            rationale=m.rationale,
            created_at=m.created_at,
        )
