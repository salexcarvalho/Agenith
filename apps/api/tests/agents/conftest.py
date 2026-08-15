from tests.tenancy_conftest_shared import (  # noqa: F401
    _clean_tenancy_tables,
    client,
    db_engine,
    new_client_for,
    register_and_login,
    seed_project_membership,
    seed_workspace_membership,
    sent_emails,
    sent_pushes,
    user_id_of,
)


def setup_project(test_client, test_sent_emails, suffix: str):
    """Register+login the primary client, create Org/Workspace/Project (creator=PROJECT_MANAGER)."""
    register_and_login(test_client, test_sent_emails, f"agents-{suffix}@example.com")
    org = test_client.post("/organizations", json={"name": f"AgentsCo-{suffix}"}).json()
    ws = test_client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = test_client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project


def enable(test_client, project_id: str, agent_id: str = "idea-analyst"):
    return test_client.patch(
        f"/projects/{project_id}/agents/enablements/{agent_id}", json={"enabled": True}
    ).json()
