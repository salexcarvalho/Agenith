import httpx

from tests.tenancy_conftest_shared import (  # noqa: F401
    _clean_tenancy_tables,
    client,
    db_engine,
    new_client_for,
    register_and_login,
    seed_organization_membership,
    seed_workspace_membership,
    sent_emails,
    sent_pushes,
    user_id_of,
)

VALID_KEYS = {
    "openai": "sk-" + "a" * 30,
    "anthropic": "sk-ant-" + "a" * 30,
    "google": "AIza" + "a" * 35,
    "nvidia": "nvapi-" + "a" * 30,
}


def setup_org(test_client, test_sent_emails, suffix: str):
    """Register+login the primary client, create an Organization (creator=OWNER)."""
    register_and_login(test_client, test_sent_emails, f"ai-{suffix}@example.com")
    org = test_client.post("/organizations", json={"name": f"AiCo-{suffix}"}).json()
    return org


def setup_org_and_workspace(test_client, test_sent_emails, suffix: str):
    """Creates an Org+Workspace and seeds the creator as Workspace OWNER.

    Creating a Workspace does NOT auto-grant its creator a WorkspaceMembership (only
    Organization-level membership) — Workspace-scoped endpoints require an explicit
    membership row, seeded here the same way tests/organizations does it.
    """
    org = setup_org(test_client, test_sent_emails, suffix)
    ws = test_client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    seed_workspace_membership(user_id_of(test_client), ws["id"], "OWNER")
    return org, ws


def setup_project(test_client, test_sent_emails, suffix: str):
    """Creates Org/Workspace/Project (creator=OWNER at every level, PROJECT_MANAGER on Project)."""
    org, ws = setup_org_and_workspace(test_client, test_sent_emails, suffix)
    project = test_client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project


def setup_eligible_model(test_client, test_sent_emails, suffix: str, provider: str = "openai", model_id: str = "gpt-4.1"):
    """Org/Workspace/Project + a configured, registered, enabled model — ready to invoke."""
    org, ws, project = setup_project(test_client, test_sent_emails, suffix)
    test_client.post(
        f"/organizations/{org['id']}/ai/providers/{provider}/credential", json={"api_key": VALID_KEYS[provider]}
    )
    entry = test_client.post(
        f"/organizations/{org['id']}/ai/catalog",
        json={"provider": provider, "model_id": model_id, "capabilities": {}},
    ).json()
    test_client.patch(f"/organizations/{org['id']}/ai/catalog/{entry['id']}", json={"enabled": True})
    return org, ws, project


def mock_transport(json_body: dict, status_code: int = 200) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=json_body)

    return httpx.MockTransport(handler)


def failing_transport(status_code: int = 500) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json={"error": "boom"})

    return httpx.MockTransport(handler)


OPENAI_SUCCESS_BODY = {
    "choices": [{"message": {"content": "hello world"}, "finish_reason": "stop"}],
    "usage": {"prompt_tokens": 10, "completion_tokens": 5},
}
