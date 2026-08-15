from tests.speckit.conftest import create_approved_idea, new_client_for, setup_project


class TestTenantIsolation:
    def test_non_member_context_access_denied(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "tenant-context")
        idea = create_approved_idea(client, project["id"])
        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()

        outsider = new_client_for(client, sent_emails, "speckit-outsider1@example.com")
        resp = outsider.get(f"/projects/{project['id']}/speckit/contexts/{context['id']}")
        assert resp.status_code == 404

    def test_non_member_export_history_access_denied(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "tenant-exports")
        outsider = new_client_for(client, sent_emails, "speckit-outsider2@example.com")
        resp = outsider.get(f"/projects/{project['id']}/speckit/exports")
        assert resp.status_code == 404

    def test_non_member_build_context_denied(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "tenant-build")
        outsider = new_client_for(client, sent_emails, "speckit-outsider3@example.com")
        resp = outsider.post(f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [], "task_ids": []})
        assert resp.status_code == 404
