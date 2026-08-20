"""Feature 033 US1/US2 — inbound mirror + divergence (T010/T014)."""
import hashlib
import hmac
import json
import uuid

import httpx

from tests.integrations.github.conftest import (
    GITHUB_ISSUE_BODY,
    connect_and_link,
    setup_project_with_task,
)

SECRET = "whsec-0123456789abcdef"


def _mock_issue_creation(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and "/issues" in str(request.url):
            return httpx.Response(201, json=GITHUB_ISSUE_BODY)
        return httpx.Response(200, json={"login": "octocat"})

    monkeypatch.setattr(
        "agenith.integrations.github.domain.github_client.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )


def _linked_task(client, sent_emails, monkeypatch, suffix):
    """Project + task with a created GitHub issue (external_id=42) and a webhook secret set."""
    org, _, project, task = setup_project_with_task(client, sent_emails, suffix)
    connect_and_link(client, org["id"], project["id"], monkeypatch)
    assert client.put(
        f"/organizations/{org['id']}/integrations/github/webhook-secret", json={"secret": SECRET}
    ).status_code == 204
    client.put(
        f"/project/{project['id']}/approvals/policy/EXTERNAL_WRITE", json={"autonomy_level": "AUTO"}
    )
    _mock_issue_creation(monkeypatch)
    created = client.post(
        f"/tasks/{task['id']}/integrations/github/issue", json={"title": "t", "body": "b"}
    )
    assert created.status_code in (200, 201), created.text
    return org, project, task


def _deliver(client, org_id, event, payload, secret=SECRET, delivery=None, signature=None):
    body = json.dumps(payload).encode()
    sig = signature or "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return client.post(
        f"/webhooks/github/{org_id}",
        content=body,
        headers={
            "X-GitHub-Event": event,
            "X-GitHub-Delivery": delivery or str(uuid.uuid4()),
            "X-Hub-Signature-256": sig,
            "Content-Type": "application/json",
        },
    )


def _closed_issue_payload(number=42, updated="2026-08-20T12:00:00Z"):
    return {
        "action": "closed",
        "issue": {"number": number, "updated_at": updated},
        "repository": {"full_name": "octocat/hello-world"},
    }


class TestWebhookMirror:
    def test_issue_close_mirrors_state_without_touching_domain(self, client, sent_emails, monkeypatch):
        org, _, task = _linked_task(client, sent_emails, monkeypatch, "wh-mirror")
        before = client.get(f"/tasks/{task['id']}").json()

        resp = _deliver(client, org["id"], "issues", _closed_issue_payload())
        assert resp.status_code == 202, resp.text
        assert resp.json()["outcome"] == "applied"

        mirror = client.get(f"/tasks/{task['id']}/integrations/github/mirror").json()
        assert mirror["refs"][0]["issue_state"] == "closed"
        after = client.get(f"/tasks/{task['id']}").json()
        assert (after["title"], after["column_id"], after["description"]) == (
            before["title"], before["column_id"], before["description"],
        )

    def test_pr_and_commit_events_add_ref_items(self, client, sent_emails, monkeypatch):
        org, _, task = _linked_task(client, sent_emails, monkeypatch, "wh-items")
        _deliver(client, org["id"], "pull_request", {
            "action": "opened",
            "pull_request": {
                "number": 9, "title": "Fix #42", "body": "", "state": "open",
                "html_url": "https://github.com/octocat/hello-world/pull/9", "head": {"ref": "feature/x"},
            },
            "repository": {"full_name": "octocat/hello-world"},
        })
        _deliver(client, org["id"], "push", {
            "commits": [{"id": "abc123", "message": "closes #42", "url": "https://example.com/c"}],
            "repository": {"full_name": "octocat/hello-world"},
        })
        mirror = client.get(f"/tasks/{task['id']}/integrations/github/mirror").json()
        kinds = {(i["kind"], i["identifier"]) for i in mirror["refs"][0]["items"]}
        assert kinds == {("pr", "9"), ("commit", "abc123")}

    def test_duplicate_delivery_has_no_effect(self, client, sent_emails, monkeypatch):
        org, _, task = _linked_task(client, sent_emails, monkeypatch, "wh-dedup")
        delivery = str(uuid.uuid4())
        first = _deliver(client, org["id"], "issues", _closed_issue_payload(), delivery=delivery)
        assert first.json()["outcome"] == "applied"
        replay = _deliver(
            client, org["id"], "issues",
            _closed_issue_payload(updated="2026-08-20T18:00:00Z"), delivery=delivery,
        )
        assert replay.status_code == 202
        assert replay.json()["outcome"] == "duplicate"
        mirror = client.get(f"/tasks/{task['id']}/integrations/github/mirror").json()
        assert mirror["refs"][0]["issue_state_updated_at"].startswith("2026-08-20T12:00")

    def test_invalid_signature_rejected_uniformly(self, client, sent_emails, monkeypatch):
        org, _, task = _linked_task(client, sent_emails, monkeypatch, "wh-sig")
        bad = _deliver(client, org["id"], "issues", _closed_issue_payload(), secret="wrong-secret-000000")
        assert bad.status_code == 401
        mirror = client.get(f"/tasks/{task['id']}/integrations/github/mirror").json()
        assert mirror["refs"][0]["issue_state"] != "closed"

    def test_unlinked_issue_and_unsupported_event_return_202(self, client, sent_emails, monkeypatch):
        org, _, _task = _linked_task(client, sent_emails, monkeypatch, "wh-nomatch")
        nomatch = _deliver(client, org["id"], "issues", _closed_issue_payload(number=999))
        assert (nomatch.status_code, nomatch.json()["outcome"]) == (202, "no_match")
        unsupported = _deliver(client, org["id"], "issues", {
            "action": "labeled", "issue": {"number": 42},
            "repository": {"full_name": "octocat/hello-world"},
        })
        assert (unsupported.status_code, unsupported.json()["outcome"]) == (202, "unsupported")

    def test_stale_out_of_order_event_is_dropped(self, client, sent_emails, monkeypatch):
        org, _, task = _linked_task(client, sent_emails, monkeypatch, "wh-stale")
        _deliver(client, org["id"], "issues", _closed_issue_payload(updated="2026-08-20T12:00:00Z"))
        stale = _deliver(client, org["id"], "issues", {
            "action": "reopened",
            "issue": {"number": 42, "updated_at": "2026-08-20T09:00:00Z"},
            "repository": {"full_name": "octocat/hello-world"},
        })
        assert stale.json()["outcome"] == "stale"
        mirror = client.get(f"/tasks/{task['id']}/integrations/github/mirror").json()
        assert mirror["refs"][0]["issue_state"] == "closed"


class TestDivergence:
    def test_closed_issue_with_task_not_in_last_column_diverges_and_move_clears(
        self, client, sent_emails, monkeypatch
    ):
        org, _project, task = _linked_task(client, sent_emails, monkeypatch, "wh-diverge")
        _deliver(client, org["id"], "issues", _closed_issue_payload())
        mirror = client.get(f"/tasks/{task['id']}/integrations/github/mirror").json()
        assert mirror["refs"][0]["diverged"] is True

        board = client.get(f"/boards/{task['board_id']}").json()
        last_column = max(board["columns"], key=lambda c: c["position"])
        moved = client.post(
            f"/tasks/{task['id']}/move", json={"column_id": last_column["id"], "position": "zz"}
        )
        assert moved.status_code == 200, moved.text
        mirror = client.get(f"/tasks/{task['id']}/integrations/github/mirror").json()
        assert mirror["refs"][0]["diverged"] is False

    def test_open_issue_never_diverges(self, client, sent_emails, monkeypatch):
        org, _, task = _linked_task(client, sent_emails, monkeypatch, "wh-open")
        _deliver(client, org["id"], "issues", {
            "action": "reopened",
            "issue": {"number": 42, "updated_at": "2026-08-20T12:00:00Z"},
            "repository": {"full_name": "octocat/hello-world"},
        })
        mirror = client.get(f"/tasks/{task['id']}/integrations/github/mirror").json()
        assert mirror["refs"][0]["diverged"] is False
