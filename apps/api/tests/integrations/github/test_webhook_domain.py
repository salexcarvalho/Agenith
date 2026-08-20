"""Feature 033 — webhook domain unit tests (T005): signature, ref extraction, parsing."""
import hashlib
import hmac

from agenith.integrations.github.domain.webhook import (
    IssueEvent,
    extract_issue_refs,
    parse_event,
    verify_signature,
)

SECRET = "wh-secret"
PAYLOAD = b'{"zen": "Design for failure."}'


def _sign(secret: str, payload: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


class TestVerifySignature:
    def test_valid_signature_passes(self):
        assert verify_signature(SECRET, PAYLOAD, _sign(SECRET, PAYLOAD)) is True

    def test_wrong_secret_missing_or_malformed_header_fail(self):
        assert verify_signature(SECRET, PAYLOAD, _sign("other", PAYLOAD)) is False
        assert verify_signature(SECRET, PAYLOAD, None) is False
        assert verify_signature(SECRET, PAYLOAD, "sha1=deadbeef") is False


class TestExtractIssueRefs:
    def test_hash_and_url_forms(self):
        refs = extract_issue_refs("Fixes #12 and #7", "see https://github.com/o/r/issues/33")
        assert refs == {12, 7, 33}

    def test_ignores_non_refs(self):
        assert extract_issue_refs("word#5 has no ref", None, "PR55 either") == set()


class TestParseEvent:
    def test_issue_closed(self):
        event = parse_event("issues", {
            "action": "closed",
            "issue": {"number": 4, "updated_at": "2026-08-20T10:00:00Z"},
            "repository": {"full_name": "octocat/hello-world"},
        })
        assert isinstance(event, IssueEvent)
        assert (event.issue_number, event.state) == (4, "closed")
        assert event.updated_at is not None

    def test_unsupported_action_and_event(self):
        assert parse_event("issues", {"action": "labeled", "issue": {"number": 1}}) is None
        assert parse_event("star", {"action": "created"}) is None

    def test_pull_request_with_issue_ref(self):
        items = parse_event("pull_request", {
            "action": "opened",
            "pull_request": {
                "number": 9, "title": "Fix #4", "body": None, "state": "open",
                "html_url": "https://github.com/o/r/pull/9", "head": {"ref": "feature/x"},
            },
            "repository": {"full_name": "o/r"},
        })
        assert isinstance(items, list) and len(items) == 1
        assert items[0].kind == "pr" and items[0].issue_numbers == frozenset({4})

    def test_pull_request_without_refs_yields_empty(self):
        assert parse_event("pull_request", {
            "action": "opened",
            "pull_request": {"number": 9, "title": "No refs", "body": "", "state": "open", "head": {}},
        }) == []

    def test_push_commits(self):
        items = parse_event("push", {
            "commits": [
                {"id": "abc123", "message": "fix: closes #4", "url": "https://github.com/o/r/commit/abc123"},
                {"id": "def456", "message": "chore: unrelated"},
            ],
            "repository": {"full_name": "o/r"},
        })
        assert isinstance(items, list) and len(items) == 1
        assert items[0].kind == "commit" and items[0].identifier == "abc123"
