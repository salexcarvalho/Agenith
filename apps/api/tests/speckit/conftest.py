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
    register_and_login(test_client, test_sent_emails, f"speckit-{suffix}@example.com")
    org = test_client.post("/organizations", json={"name": f"SpecKitCo-{suffix}"}).json()
    ws = test_client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = test_client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project


def create_approved_idea(test_client, project_id: str, title: str = "An Idea") -> dict:
    idea = test_client.post(f"/projects/{project_id}/ideas", json={"title": title}).json()
    test_client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "PROPOSED"})
    test_client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "IN_REVIEW"})
    test_client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "APPROVED"})
    return test_client.get(f"/ideas/{idea['id']}").json()


def create_draft_idea(test_client, project_id: str, title: str = "A Draft Idea") -> dict:
    return test_client.post(f"/projects/{project_id}/ideas", json={"title": title}).json()


def create_task(test_client, project_id: str, title: str = "A Task") -> dict:
    board = test_client.post(f"/projects/{project_id}/boards", json={"name": "Board 1"}).json()
    column_id = board["columns"][0]["id"]
    return test_client.post(f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": title}).json()
