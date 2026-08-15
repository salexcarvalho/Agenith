from tests.tenancy_conftest_shared import (  # noqa: F401
    _clean_tenancy_tables,
    client,
    db_engine,
    new_client_for,
    register_and_login,
    seed_project_membership,
    sent_emails,
    sent_pushes,
    user_id_of,
)


def setup_project(test_client, test_sent_emails, suffix: str):
    """Register+login the primary client, create Org/Workspace/Project (creator=PROJECT_MANAGER)."""
    register_and_login(test_client, test_sent_emails, f"tasks-{suffix}@example.com")
    org = test_client.post("/organizations", json={"name": f"TasksCo-{suffix}"}).json()
    ws = test_client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = test_client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project


def setup_board(test_client, project_id: str, suffix: str = "b"):
    """Create a Board (with the default 5-column template) within `project_id`."""
    board = test_client.post(
        f"/projects/{project_id}/boards", json={"name": f"Board-{suffix}"}
    ).json()
    return board


def setup_project_with_board(test_client, test_sent_emails, suffix: str):
    """Convenience: setup_project + setup_board in one call."""
    org, ws, project = setup_project(test_client, test_sent_emails, suffix)
    board = setup_board(test_client, project["id"], suffix)
    return org, ws, project, board
