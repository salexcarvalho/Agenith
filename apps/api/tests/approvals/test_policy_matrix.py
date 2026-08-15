import pytest

from agenith.approvals.domain.entities import AutonomyLevel, RiskClass
from agenith.approvals.domain.errors import PolicyFloorViolation
from agenith.approvals.domain.policy_matrix import default_for, validate_floor


class TestPolicyMatrix:
    def test_all_six_risk_classes_have_a_defined_default(self):
        for risk_class in RiskClass:
            default = default_for(risk_class)
            assert isinstance(default, AutonomyLevel)

    def test_read_and_generate_default_to_auto(self):
        assert default_for(RiskClass.READ) == AutonomyLevel.AUTO
        assert default_for(RiskClass.GENERATE) == AutonomyLevel.AUTO

    def test_write_classes_default_to_human_required(self):
        for risk_class in (
            RiskClass.INTERNAL_WRITE,
            RiskClass.EXTERNAL_WRITE,
            RiskClass.DESTRUCTIVE,
            RiskClass.SECURITY_SENSITIVE,
        ):
            assert default_for(risk_class) == AutonomyLevel.HUMAN_REQUIRED

    @pytest.mark.parametrize("risk_class", [RiskClass.DESTRUCTIVE, RiskClass.SECURITY_SENSITIVE])
    @pytest.mark.parametrize("level", [AutonomyLevel.AUTO, AutonomyLevel.SUPERVISED])
    def test_floor_rejects_auto_and_supervised_for_destructive_and_security_sensitive(self, risk_class, level):
        with pytest.raises(PolicyFloorViolation):
            validate_floor(risk_class, level)

    @pytest.mark.parametrize("risk_class", [RiskClass.DESTRUCTIVE, RiskClass.SECURITY_SENSITIVE])
    def test_floor_permits_human_required_and_read_only(self, risk_class):
        validate_floor(risk_class, AutonomyLevel.HUMAN_REQUIRED)
        validate_floor(risk_class, AutonomyLevel.READ_ONLY)

    def test_floor_does_not_restrict_read_or_generate(self):
        validate_floor(RiskClass.READ, AutonomyLevel.AUTO)
        validate_floor(RiskClass.GENERATE, AutonomyLevel.AUTO)
        validate_floor(RiskClass.INTERNAL_WRITE, AutonomyLevel.AUTO)
