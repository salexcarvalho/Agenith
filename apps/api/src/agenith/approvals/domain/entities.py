"""Framework-free domain dataclasses for the Approval Engine (feature 013, Constitution VII)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class RiskClass(str, Enum):
    """Action risk classes (PRD §14, FR-001)."""

    READ = "READ"
    GENERATE = "GENERATE"
    INTERNAL_WRITE = "INTERNAL_WRITE"
    EXTERNAL_WRITE = "EXTERNAL_WRITE"
    DESTRUCTIVE = "DESTRUCTIVE"
    SECURITY_SENSITIVE = "SECURITY_SENSITIVE"


class AutonomyLevel(str, Enum):
    """Autonomy levels (PRD §14, FR-001)."""

    READ_ONLY = "READ_ONLY"
    AUTO = "AUTO"
    SUPERVISED = "SUPERVISED"
    HUMAN_REQUIRED = "HUMAN_REQUIRED"


class ScopeType(str, Enum):
    PROJECT = "project"
    WORKSPACE = "workspace"
    ORGANIZATION = "organization"


class RequestStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class DecisionType(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"


class PolicyCheckOutcome(str, Enum):
    """check_policy()'s four possible outcomes (FR-005)."""

    PROCEED = "proceed"
    PROCEED_WITH_LOG = "proceed_with_log"
    BLOCKED_PENDING_APPROVAL = "blocked_pending_approval"
    BLOCKED_UNCONDITIONALLY = "blocked_unconditionally"


@dataclass
class ApprovalPolicy:
    id: uuid.UUID
    scope_type: ScopeType
    scope_id: uuid.UUID
    risk_class: RiskClass
    autonomy_level: AutonomyLevel
    set_by: uuid.UUID
    updated_at: datetime


@dataclass
class ApprovalRequest:
    id: uuid.UUID
    project_id: uuid.UUID
    risk_class: RiskClass
    action_context: dict
    initiating_actor_id: uuid.UUID
    status: RequestStatus
    created_at: datetime
    resolved_at: datetime | None


@dataclass
class ApprovalDecision:
    id: uuid.UUID
    request_id: uuid.UUID
    approver_id: uuid.UUID
    decision: DecisionType
    rationale: str
    created_at: datetime
