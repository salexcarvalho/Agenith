"""Feature 032 US1 — batch issue creation as one gated human action (T007/T008)."""
import json

import httpx

from tests.integrations.github.conftest import (
    GITHUB_ISSUE_BODY,
    connect_and_link,
    new_client_for,
    seed_project_membership,
    setup_project_with_task,
    user_id_of,
)


def _mock_github(monkeypatch, fail_titles: set[str] | None = None, capture: list | None = None):
    fail_titles = fail_titles or set()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and "/issues" in str(request.url):
            payload = json.loads(request.content)
            if capture is not None:
                capture.append(payload)
            if payload.get("title") in fail_titles:
                return httpx.Response(502, json={"message": "upstream"})
            return httpx.Response(201, json=GITHUB_ISSUE_BODY)
        return httpx.Response(200, json={"login": "octocat"})

    monkeypatch.setattr(
        "agenith.integrations.github.domain.github_client.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )


def _more_tasks(client, project_id: str, titles: list[str]) -> list[str]:
    board_id = client.get(f"/projects/{project_id}/boards").json()["boards"][0]["id"]
    column_id = client.get(f"/boards/{board_id}").json()["columns"][0]["id"]
    ids = []
    for title in titles:
        task = client.post(
            f"/boards/{board_id}/tasks", json={"column_id": column_id, "title": title}
        ).json()
        ids.append(task["id"])
    return ids


def _auto_external_writes(client, project_id: str):
    client.put(
        f"/project/{project_id}/approvals/policy/EXTERNAL_WRITE", json={"autonomy_level": "AUTO"}
    )


class TestIssueBatch:
    def test_batch_creates_one_issue_per_task_with_footer(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "batch-happy")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        _auto_external_writes(client, project["id"])
        captured: list = []
        _mock_github(monkeypatch, capture=captured)

        extra = _more_tasks(client, project["id"], ["Segunda task", "Terceira task"])
        task_ids = [task["id"], *extra]

        response = client.post(
            f"/projects/{project['id']}/github/issue-batches", json={"task_ids": task_ids}
        )
        assert response.status_code == 200, response.text
        outcomes = response.json()["outcomes"]
        assert [o["status"] for o in outcomes] == ["created"] * 3
        # FR-005: every body carries the traceability footer with a branch suggestion
        assert all("Agenith task:" in p["body"] and "Suggested branch: `feature/" in p["body"] for p in captured)
        # durable record: second batch with same task rejected as already linked
        again = client.post(
            f"/projects/{project['id']}/github/issue-batches", json={"task_ids": [task_ids[0]]}
        )
        assert again.status_code == 400
        assert again.json()["detail"]["error"]["code"] == "task_already_linked"

    def test_default_policy_blocks_with_zero_calls_then_approval_unblocks(
        self, client, sent_emails, monkeypatch
    ):
        org, _, project, task = setup_project_with_task(client, sent_emails, "batch-block")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        captured: list = []
        _mock_github(monkeypatch, capture=captured)

        blocked = client.post(
            f"/projects/{project['id']}/github/issue-batches", json={"task_ids": [task["id"]]}
        )
        assert blocked.status_code == 202, blocked.text
        request_id = blocked.json()["approval_request_id"]
        assert captured == []  # SC-004: zero GitHub calls while blocked

        approver = new_client_for(client, sent_emails, "batch-approver@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)
        approver.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "Lote revisado."},
        )

        unblocked = client.post(
            f"/projects/{project['id']}/github/issue-batches", json={"task_ids": [task["id"]]}
        )
        assert unblocked.status_code == 200, unblocked.text
        assert unblocked.json()["outcomes"][0]["status"] == "created"
        assert len(captured) == 1

    def test_partial_github_failure_reports_per_task_without_rollback(
        self, client, sent_emails, monkeypatch
    ):
        org, _, project, task = setup_project_with_task(client, sent_emails, "batch-partial")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        _auto_external_writes(client, project["id"])
        _mock_github(monkeypatch, fail_titles={"Vai falhar"})

        extra = _more_tasks(client, project["id"], ["Vai falhar"])
        response = client.post(
            f"/projects/{project['id']}/github/issue-batches",
            json={"task_ids": [task["id"], *extra]},
        )
        assert response.status_code == 200, response.text
        by_status = {o["status"] for o in response.json()["outcomes"]}
        assert by_status == {"created", "failed"}
        # SC-003: the failed task has no ref and can be retried
        retry = client.post(
            f"/projects/{project['id']}/github/issue-batches", json={"task_ids": extra}
        )
        assert retry.status_code == 200

    def test_validation_guards(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "batch-guards")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        _auto_external_writes(client, project["id"])

        too_many = client.post(
            f"/projects/{project['id']}/github/issue-batches",
            json={"task_ids": [task["id"]] * 31},
        )
        assert too_many.status_code in (400, 422)  # cap (service) or pydantic max_length

    def test_viewer_cannot_submit_batches(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "batch-authz")
        connect_and_link(client, org["id"], project["id"], monkeypatch)

        viewer = new_client_for(client, sent_emails, "batch-viewer@example.com")
        seed_project_membership(user_id_of(viewer), project["id"], "VIEWER")
        assert viewer.post(
            f"/projects/{project['id']}/github/issue-batches", json={"task_ids": [task["id"]]}
        ).status_code == 403
