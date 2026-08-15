from tests.approvals.conftest import setup_project
from tests.tenancy_conftest_shared import seed_workspace_membership, user_id_of


class TestGetPolicy:
    def test_unconfigured_risk_class_returns_fail_closed_default(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "defaults")
        listing = client.get(f"/project/{project['id']}/approvals/policy").json()
        by_class = {r["risk_class"]: r for r in listing}

        assert by_class["READ"]["autonomy_level"] == "AUTO"
        assert by_class["READ"]["is_default"] is True
        assert by_class["GENERATE"]["autonomy_level"] == "AUTO"
        assert by_class["INTERNAL_WRITE"]["autonomy_level"] == "HUMAN_REQUIRED"
        assert by_class["EXTERNAL_WRITE"]["autonomy_level"] == "HUMAN_REQUIRED"
        assert by_class["DESTRUCTIVE"]["autonomy_level"] == "HUMAN_REQUIRED"
        assert by_class["SECURITY_SENSITIVE"]["autonomy_level"] == "HUMAN_REQUIRED"
        assert len(listing) == 6

    def test_workspace_and_organization_scope_also_return_all_six_defaults(self, client, sent_emails):
        org, ws, _project = setup_project(client, sent_emails, "scopes")
        # Creating a Workspace does not auto-create a WorkspaceMembership for the creator (only
        # OrganizationMembership + ProjectMembership are auto-created) — matches 010's precedent
        # of requiring an explicit WorkspaceMembership row for workspace-scoped reads.
        seed_workspace_membership(user_id_of(client), ws["id"], role="OWNER")
        ws_listing = client.get(f"/workspace/{ws['id']}/approvals/policy").json()
        org_listing = client.get(f"/organization/{org['id']}/approvals/policy").json()
        assert len(ws_listing) == 6
        assert len(org_listing) == 6
