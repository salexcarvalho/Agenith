from tests.agents.conftest import enable, new_client_for, setup_project


class TestTenantIsolation:
    def test_non_member_enable_attempt_denied(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "tenant-enable")
        outsider = new_client_for(client, sent_emails, "agents-outsider1@example.com")
        resp = outsider.patch(
            f"/projects/{project['id']}/agents/enablements/idea-analyst", json={"enabled": True}
        )
        assert resp.status_code == 404

    def test_non_member_start_run_denied(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "tenant-run")
        enable(client, project["id"])
        outsider = new_client_for(client, sent_emails, "agents-outsider2@example.com")
        resp = outsider.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        assert resp.status_code == 404

    def test_non_member_view_run_denied(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "tenant-view")
        enable(client, project["id"])
        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        ).json()
        outsider = new_client_for(client, sent_emails, "agents-outsider3@example.com")
        resp = outsider.get(f"/projects/{project['id']}/agents/runs/{run['id']}")
        assert resp.status_code == 404

    def test_non_member_memory_read_denied(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "tenant-memory-read")
        enable(client, project["id"])
        client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        outsider = new_client_for(client, sent_emails, "agents-outsider4@example.com")
        resp = outsider.get(f"/projects/{project['id']}/memory")
        assert resp.status_code == 404

    def test_non_member_memory_delete_denied(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "tenant-memory-delete")
        enable(client, project["id"])
        client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        record = client.get(f"/projects/{project['id']}/memory").json()[0]
        outsider = new_client_for(client, sent_emails, "agents-outsider5@example.com")
        resp = outsider.delete(f"/projects/{project['id']}/memory/{record['id']}")
        assert resp.status_code == 404
