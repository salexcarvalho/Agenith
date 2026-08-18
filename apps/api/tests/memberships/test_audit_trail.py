"""Authorization audit trail listing (feature 004, FR-017/FR-019)."""
from tests.tenancy_conftest_shared import new_client_for, register_and_login, user_id_of


class TestAuditListingScope:
    """`organization_id` is a filter, not a precondition (contracts/rbac-invitations-api.md).

    It used to be a required query parameter, so a caller could not ask for their own audit
    trail without naming one Organization — impossible to use from a multi-organization shell,
    and a divergence from the documented response shape.
    """

    @staticmethod
    def _org_with_an_event(client, sent_emails, name: str, invitee_email: str) -> str:
        """Create an Organization and produce one authorization event inside it.

        Founding an Organization is not itself an authorization event, so the trail stays empty
        until a membership decision happens.
        """
        org = client.post("/organizations", json={"name": name}).json()
        workspace = client.get("/workspaces", params={"organization_id": org["id"]}).json()[0]
        project = client.post(
            "/projects",
            json={"workspace_id": workspace["id"], "name": "P", "visibility": "PRIVATE"},
        ).json()
        invitee = new_client_for(client, sent_emails, invitee_email)
        client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(user_id_of(invitee)), "suggested_role": "MEMBER"},
        )
        return org["id"]

    def test_listing_without_a_filter_spans_every_organization_the_caller_belongs_to(
        self, client, sent_emails
    ) -> None:
        register_and_login(client, sent_emails, "audit-scope@example.com")
        first = self._org_with_an_event(client, sent_emails, "Audit One", "audit-inv1@example.com")
        second = self._org_with_an_event(client, sent_emails, "Audit Two", "audit-inv2@example.com")

        response = client.get("/authorization-audit-events")

        assert response.status_code == 200, response.text
        organizations = {event["organization_id"] for event in response.json()["events"]}
        assert {first, second} <= organizations

    def test_filtering_narrows_to_one_organization(self, client, sent_emails) -> None:
        register_and_login(client, sent_emails, "audit-scope2@example.com")
        first = self._org_with_an_event(client, sent_emails, "Audit Three", "audit-inv3@example.com")
        self._org_with_an_event(client, sent_emails, "Audit Four", "audit-inv4@example.com")

        response = client.get("/authorization-audit-events", params={"organization_id": first})

        assert response.status_code == 200, response.text
        assert {event["organization_id"] for event in response.json()["events"]} == {first}

    def test_filtering_by_a_foreign_organization_is_not_enumerable(self, client, sent_emails) -> None:
        register_and_login(client, sent_emails, "audit-owner@example.com")
        owned = client.post("/organizations", json={"name": "Audit Five"}).json()

        stranger = new_client_for(client, sent_emails, "audit-stranger@example.com")

        assert (
            stranger.get(
                "/authorization-audit-events", params={"organization_id": owned["id"]}
            ).status_code
            == 404
        )


class TestAuditEventTenancyPath:
    """Every event stores its full Organization/Workspace/Project path.

    Invitation-lifecycle events used to record only `project_id`. Since the listing filters on
    `organization_id`, those rows were written and then unreachable — the audit trail FR-017
    requires existed in the table but could never be read back.
    """

    def test_invitation_events_are_retrievable_from_the_organization_listing(
        self, client, sent_emails
    ) -> None:
        register_and_login(client, sent_emails, "audit-path@example.com")
        org = client.post("/organizations", json={"name": "Path Co"}).json()
        workspace = client.get("/workspaces", params={"organization_id": org["id"]}).json()[0]
        project = client.post(
            "/projects",
            json={"workspace_id": workspace["id"], "name": "P", "visibility": "PRIVATE"},
        ).json()
        invitee = new_client_for(client, sent_emails, "audit-path-invitee@example.com")
        invitee_id = user_id_of(invitee)

        invitation = client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
        ).json()
        client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/approve")
        invitee.post(f"/invitations/{invitation['id']}/accept")
        client.post(f"/projects/{project['id']}/members/{invitee_id}/revoke")

        events = client.get(
            "/authorization-audit-events", params={"organization_id": org["id"]}
        ).json()["events"]

        recorded = {event["event_type"] for event in events}
        assert {
            "invitation_proposed",
            "invitation_approved",
            "invitation_accepted",
            "membership_revoked",
        } <= recorded, f"only got {sorted(recorded)}"
        for event in events:
            assert event["organization_id"] == org["id"]
            if event["project_id"] is not None:
                assert event["workspace_id"] == workspace["id"], (
                    f"{event['event_type']} lost the workspace in its tenancy path"
                )
