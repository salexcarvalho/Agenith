from tests.agents.conftest import enable, new_client_for, setup_project


class TestMemory:
    def test_run_completion_writes_memory_with_full_provenance(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "memory-provenance")
        enable(client, project["id"])
        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        ).json()

        records = client.get(f"/projects/{project['id']}/memory").json()
        assert len(records) == 1
        record = records[0]
        assert record["source_run_id"] == run["id"]
        assert record["source_agent_id"] == "idea-analyst"
        assert record["created_at"] is not None
        assert record["content"]

    def test_memory_read_and_write_appear_in_run_step_history(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "memory-steps")
        enable(client, project["id"])
        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        ).json()

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        memory_steps = [s for s in fetched["steps"] if s["kind"] == "memory_access"]
        assert len(memory_steps) >= 1

    def test_non_member_cannot_read_project_memory(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "memory-tenant")
        enable(client, project["id"])
        client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        outsider = new_client_for(client, sent_emails, "memory-outsider@example.com")
        resp = outsider.get(f"/projects/{project['id']}/memory")
        assert resp.status_code == 404
