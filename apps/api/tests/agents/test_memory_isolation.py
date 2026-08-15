import inspect

from tests.agents.conftest import enable, seed_workspace_membership, setup_project, user_id_of


class TestMemoryIsolation:
    def test_same_project_memory_retrieval_needs_no_configuration(self, client, sent_emails):
        """FR-004: reading a Project's own memory works with zero grant/policy setup."""
        _, _, project = setup_project(client, sent_emails, "memiso-default")
        enable(client, project["id"])
        client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        resp = client.get(f"/projects/{project['id']}/memory")
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    def test_cross_project_memory_without_grant_returns_empty_not_error(self, client, sent_emails):
        """FR-005: no active grant → empty list, never an error, never leaked content."""
        org, _, project_a = setup_project(client, sent_emails, "memiso-nogrant-a")
        enable(client, project_a["id"])
        client.post(
            f"/projects/{project_a['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "Project A Secret"},
        )

        ws2 = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS2-nogrant"}).json()
        seed_workspace_membership(user_id_of(client), ws2["id"], "OWNER")
        project_b = client.post(
            "/projects", json={"workspace_id": ws2["id"], "name": "P2-nogrant", "visibility": "WORKSPACE"}
        ).json()

        resp = client.get(f"/projects/{project_b['id']}/memory/from/{project_a['id']}")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_write_memory_record_has_no_cross_project_parameter(self):
        """FR-013 structural guarantee: the write path cannot be pointed at a second Project."""
        from agenith.agents.infrastructure.repository import AgentRepository

        params = set(inspect.signature(AgentRepository.write_memory_record).parameters)
        assert params == {"self", "project_id", "content", "source_run_id", "source_agent_id"}

    def test_run_context_never_includes_another_projects_ideas(self, client, sent_emails):
        """FR-016/SC-003: a run in Project A must never surface Project B's Idea content."""
        org, _, project_a = setup_project(client, sent_emails, "memiso-a")
        client.post(f"/projects/{project_a['id']}/ideas", json={"title": "Project A Secret Idea"})

        ws2 = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS2"}).json()
        seed_workspace_membership(user_id_of(client), ws2["id"], "OWNER")
        project_b = client.post(
            "/projects", json={"workspace_id": ws2["id"], "name": "P2", "visibility": "WORKSPACE"}
        ).json()
        client.post(f"/projects/{project_b['id']}/ideas", json={"title": "Project B Secret Idea"})

        enable(client, project_a["id"])
        run = client.post(
            f"/projects/{project_a['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        ).json()

        fetched = client.get(f"/projects/{project_a['id']}/agents/runs/{run['id']}").json()
        assert "Project B Secret Idea" not in fetched["context_summary"]
        assert "Project A Secret Idea" in fetched["context_summary"]
