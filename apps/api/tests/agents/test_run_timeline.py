from tests.agents.conftest import (
    enable,
    new_client_for,
    seed_project_membership,
    setup_project,
    user_id_of,
)


class TestRunTimeline:
    def test_completed_run_has_full_inspectable_timeline(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "timeline")
        enable(client, project["id"])
        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "Analyze this idea"},
        ).json()

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        assert fetched["status"] == "completed"
        assert fetched["request_content"] == "Analyze this idea"
        assert len(fetched["steps"]) >= 1
        gateway_step = next(s for s in fetched["steps"] if s["kind"] == "gateway_call")
        assert gateway_step["status"] == "completed"
        assert len(fetched["artifacts"]) >= 1
        assert fetched["final_outcome_summary"]

    def test_run_visible_to_other_authorized_project_member(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "shared-view")
        enable(client, project["id"])
        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        ).json()

        other = new_client_for(client, sent_emails, "agents-teammate@example.com")
        seed_project_membership(user_id_of(other), project["id"], "MEMBER")

        resp = other.get(f"/projects/{project['id']}/agents/runs/{run['id']}")
        assert resp.status_code == 200
        assert resp.json()["id"] == run["id"]

    def test_context_summary_visible_to_inspector(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "context-visible")
        client.post(f"/projects/{project['id']}/ideas", json={"title": "Existing Idea", "description": None})
        enable(client, project["id"])
        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        ).json()

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        assert fetched["context_summary"] is not None
        assert "Existing Idea" in fetched["context_summary"]
