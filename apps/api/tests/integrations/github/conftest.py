from tests.tenancy_conftest_shared import (  # noqa: F401
    _clean_tenancy_tables,
    client,
    db_engine,
    new_client_for,
    register_and_login,
    seed_organization_membership,
    seed_project_membership,
    seed_workspace_membership,
    sent_emails,
    sent_pushes,
    user_id_of,
)

VALID_ACCESS_TOKEN = "ghp_1234567890abcdefghijklmnopqrstuvwxyz"

GITHUB_USER_BODY = {"login": "octocat-org"}
GITHUB_ISSUE_BODY = {"number": 42, "html_url": "https://github.com/octocat/hello-world/issues/42", "state": "open"}


def setup_project(test_client, test_sent_emails, suffix: str):
    """Register+login the primary client, create Org/Workspace/Project (creator=PROJECT_MANAGER,
    Workspace OWNER, Organization OWNER)."""
    register_and_login(test_client, test_sent_emails, f"gh-{suffix}@example.com")
    org = test_client.post("/organizations", json={"name": f"GithubCo-{suffix}"}).json()
    ws = test_client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = test_client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project


def setup_project_with_task(test_client, test_sent_emails, suffix: str):
    org, ws, project = setup_project(test_client, test_sent_emails, suffix)
    board = test_client.post(f"/projects/{project['id']}/boards", json={"name": "Board 1"}).json()
    column_id = board["columns"][0]["id"]
    task = test_client.post(
        f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "A Task"}
    ).json()
    return org, ws, project, task


def connect_and_link(test_client, org_id: str, project_id: str, monkeypatch, owner: str = "octocat", name: str = "hello-world"):
    import httpx

    def handler(request):
        return httpx.Response(200, json=GITHUB_USER_BODY)

    monkeypatch.setattr(
        "agenith.integrations.github.domain.github_client.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )
    test_client.post(
        f"/organizations/{org_id}/integrations/github/connection", json={"access_token": VALID_ACCESS_TOKEN}
    )
    return test_client.post(
        f"/projects/{project_id}/integrations/github/repositories",
        json={"repository_owner": owner, "repository_name": name},
    ).json()
