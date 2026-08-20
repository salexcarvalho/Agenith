"""Feature 033 — inbound webhook domain: signature verification and payload parsing.

Pure functions, no I/O. Per ADR-0014 the parsed events only ever feed the mirror; nothing
here can express a Task domain write.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass
from datetime import datetime

SUPPORTED_EVENTS = frozenset({"issues", "pull_request", "push", "check_suite"})
_ISSUE_REF_PATTERN = re.compile(r"(?:^|[^0-9A-Za-z_])#(\d+)\b|/issues/(\d+)\b")


def verify_signature(secret: str, payload: bytes, signature_header: str | None) -> bool:
    """Constant-time check of GitHub's X-Hub-Signature-256 header."""
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header)


def extract_issue_refs(*texts: str | None) -> set[int]:
    """Issue numbers referenced as #N or /issues/N in any of the given texts."""
    refs: set[int] = set()
    for text in texts:
        if not text:
            continue
        for match in _ISSUE_REF_PATTERN.finditer(text):
            refs.add(int(match.group(1) or match.group(2)))
    return refs


def _parse_ts(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


@dataclass(frozen=True)
class IssueEvent:
    action: str  # opened | closed | reopened
    issue_number: int
    state: str  # open | closed
    updated_at: datetime | None
    repository_full_name: str


@dataclass(frozen=True)
class RefItemEvent:
    kind: str  # pr | commit | check
    identifier: str
    url: str | None
    state: str | None
    issue_numbers: frozenset[int]
    repository_full_name: str


def parse_event(event: str, payload: dict) -> IssueEvent | list[RefItemEvent] | None:
    """Returns the mirror-relevant view of a webhook payload, or None when unsupported."""
    repo = (payload.get("repository") or {}).get("full_name") or ""

    if event == "issues":
        action = payload.get("action") or ""
        if action not in {"opened", "closed", "reopened"}:
            return None
        issue = payload.get("issue") or {}
        number = issue.get("number")
        if number is None:
            return None
        return IssueEvent(
            action=action,
            issue_number=int(number),
            state="closed" if action == "closed" else "open",
            updated_at=_parse_ts(issue.get("updated_at")),
            repository_full_name=repo,
        )

    if event == "pull_request":
        action = payload.get("action") or ""
        if action not in {"opened", "closed", "reopened", "edited"}:
            return None
        pr = payload.get("pull_request") or {}
        number = pr.get("number")
        if number is None:
            return None
        refs = extract_issue_refs(pr.get("title"), pr.get("body"), (pr.get("head") or {}).get("ref"))
        if not refs:
            return []
        state = "merged" if pr.get("merged") else (pr.get("state") or None)
        return [
            RefItemEvent(
                kind="pr",
                identifier=str(number),
                url=pr.get("html_url"),
                state=state,
                issue_numbers=frozenset(refs),
                repository_full_name=repo,
            )
        ]

    if event == "push":
        items: list[RefItemEvent] = []
        for commit in payload.get("commits") or []:
            refs = extract_issue_refs(commit.get("message"))
            if not refs:
                continue
            sha = commit.get("id") or ""
            items.append(
                RefItemEvent(
                    kind="commit",
                    identifier=sha,
                    url=commit.get("url"),
                    state=None,
                    issue_numbers=frozenset(refs),
                    repository_full_name=repo,
                )
            )
        return items

    if event == "check_suite":
        suite = payload.get("check_suite") or {}
        conclusion = suite.get("conclusion")
        state = conclusion or suite.get("status")  # queued/in_progress until concluded
        check_refs: set[int] = set()
        for pr in suite.get("pull_requests") or []:
            check_refs |= extract_issue_refs((pr.get("head") or {}).get("ref"), pr.get("title"))
            # PR objects in check_suite carry no body; head branch naming (feature 032's
            # feature/<ref8>-<slug>) doesn't embed the issue number, so also accept explicit
            # number matching downstream via the PR item already mirrored.
            if pr.get("number") is not None:
                check_refs.add(-int(pr["number"]))  # negative marks "match via mirrored PR number"
        if not check_refs:
            return []
        return [
            RefItemEvent(
                kind="check",
                identifier=str(suite.get("id") or suite.get("head_sha") or "check"),
                url=None,
                state=state,
                issue_numbers=frozenset(refs),
                repository_full_name=repo,
            )
        ]

    return None
