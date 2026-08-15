import uuid

from agenith.approvals.application.resolve_eligible_approvers import resolve_eligible_approvers
from tests.approvals.conftest import setup_project


def _db():
    from agenith.identity.api import dependencies as deps_module

    return deps_module._session_factory()


class TestResolveEligibleApprovers:
    def test_standard_resolution_includes_project_manager_and_approver_flagged(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "standard")
        pm_id = _user_id(client)

        # A second member with the approver flag, not PROJECT_MANAGER.
        from tests.tenancy_conftest_shared import new_client_for, seed_project_membership

        other = new_client_for(client, sent_emails, "approver-flagged@example.com")
        other_id = _user_id(other)
        seed_project_membership(other_id, project["id"], role="MEMBER", approver=True)

        initiator = uuid.uuid4()
        db = _db()
        try:
            eligible = resolve_eligible_approvers(db, uuid.UUID(project["id"]), initiator)
        finally:
            db.close()

        assert pm_id in eligible
        assert other_id in eligible

    def test_self_approval_exclusion_removes_initiator_from_standard_resolution(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "exclusion")
        pm_id = _user_id(client)

        db = _db()
        try:
            eligible = resolve_eligible_approvers(db, uuid.UUID(project["id"]), pm_id)
        finally:
            db.close()

        assert pm_id not in eligible

    def test_escalates_to_workspace_owner_when_sole_project_manager_is_initiator(self, client, sent_emails):
        """Deadlock: the Project's only eligible approver (its sole PROJECT_MANAGER) is also the
        initiator — resolution must escalate to the parent Workspace's OWNER (FR-007).
        """
        _org, ws, project = setup_project(client, sent_emails, "deadlock")
        pm_id = _user_id(client)  # PM is also the Workspace OWNER (creator of org/ws/project)

        db = _db()
        try:
            eligible = resolve_eligible_approvers(db, uuid.UUID(project["id"]), pm_id)
        finally:
            db.close()

        # The creator holds every role in this chain (Org OWNER, Workspace OWNER, Project
        # PROJECT_MANAGER) — excluded at every tier, so the ultimate escalation to Organization
        # OWNER also yields empty. Add a distinct Workspace ADMIN to prove real escalation.
        from tests.tenancy_conftest_shared import new_client_for, seed_workspace_membership

        ws_admin = new_client_for(client, sent_emails, "ws-admin@example.com")
        ws_admin_id = _user_id(ws_admin)
        seed_workspace_membership(ws_admin_id, ws["id"], role="ADMIN")

        eligible = resolve_eligible_approvers(_db(), uuid.UUID(project["id"]), pm_id)
        assert ws_admin_id in eligible
        assert pm_id not in eligible

    def test_escalates_to_organization_owner_when_workspace_has_no_eligible_owner_admin(self, client, sent_emails):
        org, _ws, project = setup_project(client, sent_emails, "org-escalation")
        pm_id = _user_id(client)  # sole PM, sole Workspace OWNER, sole Org OWNER

        from tests.tenancy_conftest_shared import new_client_for, seed_organization_membership

        org_owner_2 = new_client_for(client, sent_emails, "org-owner-2@example.com")
        org_owner_2_id = _user_id(org_owner_2)
        seed_organization_membership(org_owner_2_id, org["id"], role="OWNER")

        eligible = resolve_eligible_approvers(_db(), uuid.UUID(project["id"]), pm_id)
        assert org_owner_2_id in eligible
        assert pm_id not in eligible


def _user_id(test_client):
    from tests.tenancy_conftest_shared import user_id_of

    return user_id_of(test_client)
