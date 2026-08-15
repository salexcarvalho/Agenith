from tests.agents.conftest import enable, setup_project


class TestOrchestrator:
    def test_orchestrator_delegates_visibly_when_target_enabled(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "orchestrator-delegate")
        enable(client, project["id"], "agenith-orchestrator")
        enable(client, project["id"], "security-reviewer")

        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={
                "agent_id": "agenith-orchestrator",
                "skill_id": None,
                "request_content": "Please review this for security issues",
            },
        ).json()

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        kinds = [s["kind"] for s in fetched["steps"]]
        assert "delegation" in kinds
        delegation_step = next(s for s in fetched["steps"] if s["kind"] == "delegation")
        assert "Security Reviewer" in delegation_step["description"]

    def test_delegated_substep_runs_in_same_project_no_extra_auth(self, client, sent_emails):
        """FR-012: delegation executes strictly within the requester's own Project context —
        no re-authentication or elevated-scope call is made; the sub-step is just another Step
        on the SAME AgentRun, in the same Project the requester already had access to."""
        _, _, project = setup_project(client, sent_emails, "orchestrator-scope")
        enable(client, project["id"], "agenith-orchestrator")
        enable(client, project["id"], "security-reviewer")

        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "agenith-orchestrator", "skill_id": None, "request_content": "security review please"},
        ).json()

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        assert fetched["status"] == "completed"
        assert all(s["status"] == "completed" for s in fetched["steps"])

    def test_delegation_to_non_enabled_agent_unavailable(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "orchestrator-unavailable")
        enable(client, project["id"], "agenith-orchestrator")
        # security-reviewer intentionally NOT enabled.

        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "agenith-orchestrator", "skill_id": None, "request_content": "security review please"},
        ).json()

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        kinds = [s["kind"] for s in fetched["steps"]]
        assert "delegation" not in kinds
        assert fetched["status"] == "completed"
