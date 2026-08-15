from tests.agents.conftest import enable, setup_project


class TestStartRun:
    def test_start_run_against_enabled_agent_creates_run(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "start-run")
        enable(client, project["id"])
        resp = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "Analyze this idea"},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["agent_id"] == "idea-analyst"
        assert body["status"] == "completed"

    def test_start_run_against_non_enabled_agent_rejected(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "not-enabled")
        resp = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "agent_not_enabled"
