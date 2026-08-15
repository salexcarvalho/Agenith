"""The 4x6 default-outcome table and DESTRUCTIVE/SECURITY_SENSITIVE floor check (feature 013,
FR-003/FR-004, research.md Decision 1). Plain lookup, no rules-engine dependency.
"""
from __future__ import annotations

from agenith.approvals.domain.entities import AutonomyLevel, RiskClass
from agenith.approvals.domain.errors import PolicyFloorViolation

# FR-004: fail-closed default per risk class when no explicit policy is configured.
DEFAULT_AUTONOMY_LEVEL: dict[RiskClass, AutonomyLevel] = {
    RiskClass.READ: AutonomyLevel.AUTO,
    RiskClass.GENERATE: AutonomyLevel.AUTO,
    RiskClass.INTERNAL_WRITE: AutonomyLevel.HUMAN_REQUIRED,
    RiskClass.EXTERNAL_WRITE: AutonomyLevel.HUMAN_REQUIRED,
    RiskClass.DESTRUCTIVE: AutonomyLevel.HUMAN_REQUIRED,
    RiskClass.SECURITY_SENSITIVE: AutonomyLevel.HUMAN_REQUIRED,
}

# FR-003: these two risk classes may never resolve below HUMAN_REQUIRED. READ_ONLY is a stricter
# ceiling than HUMAN_REQUIRED (blocks unconditionally) so it remains a permitted configuration;
# only AUTO/SUPERVISED are floor violations.
_FLOOR_RISK_CLASSES = (RiskClass.DESTRUCTIVE, RiskClass.SECURITY_SENSITIVE)
_FLOOR_VIOLATING_LEVELS = (AutonomyLevel.AUTO, AutonomyLevel.SUPERVISED)


def validate_floor(risk_class: RiskClass, autonomy_level: AutonomyLevel) -> None:
    """Raises PolicyFloorViolation if this configuration would violate FR-003's floor."""
    if risk_class in _FLOOR_RISK_CLASSES and autonomy_level in _FLOOR_VIOLATING_LEVELS:
        raise PolicyFloorViolation(risk_class.value)


def default_for(risk_class: RiskClass) -> AutonomyLevel:
    return DEFAULT_AUTONOMY_LEVEL[risk_class]
