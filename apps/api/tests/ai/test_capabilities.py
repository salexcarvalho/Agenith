from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import OrganizationRole, WorkspaceRole


class TestAiCapabilities:
    def test_only_org_owner_has_credential_manage(self):
        assert has_capability("organization", OrganizationRole.OWNER, Capability.AI_CREDENTIAL_MANAGE)
        assert not has_capability("organization", OrganizationRole.ADMIN, Capability.AI_CREDENTIAL_MANAGE)
        assert not has_capability("organization", OrganizationRole.MEMBER, Capability.AI_CREDENTIAL_MANAGE)

    def test_any_org_member_has_catalog_view(self):
        for role in (OrganizationRole.OWNER, OrganizationRole.ADMIN, OrganizationRole.MEMBER):
            assert has_capability("organization", role, Capability.AI_CATALOG_VIEW)

    def test_workspace_owner_and_admin_have_override_manage(self):
        assert has_capability("workspace", WorkspaceRole.OWNER, Capability.AI_OVERRIDE_MANAGE)
        assert has_capability("workspace", WorkspaceRole.ADMIN, Capability.AI_OVERRIDE_MANAGE)
        assert not has_capability("workspace", WorkspaceRole.MEMBER, Capability.AI_OVERRIDE_MANAGE)
        assert not has_capability("workspace", WorkspaceRole.VIEWER, Capability.AI_OVERRIDE_MANAGE)

    def test_undefined_combination_fails_closed(self):
        assert not has_capability("project", "SOME_UNDEFINED_ROLE", Capability.AI_CREDENTIAL_MANAGE)
