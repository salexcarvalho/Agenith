"""Shared harness for the end-to-end quickstart validations.

Each `specs/<feature>/quickstart.md` documents acceptance scenarios as curl snippets meant to
be run by hand against `make dev-up`. Running them by hand is neither repeatable nor reviewable,
so every scenario is expressed here instead: same endpoints, same expected status codes and
payload shapes, executed against the live stack. A failing check is a real product defect, not
a script problem.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from http.cookiejar import CookieJar, DefaultCookiePolicy
from typing import Any

API = "http://localhost:8000"
MAILPIT = "http://localhost:8025"


class LocalhostSecurePolicy(DefaultCookiePolicy):
    """Send `Secure` cookies over plain HTTP to localhost, the way browsers do.

    `SESSION_COOKIE_SECURE` defaults to true and the dev overlay correctly leaves it that way.
    Browsers treat `http://localhost` as a secure context and still send the cookie;
    `http.cookiejar` does not, which would make every authenticated call here fail for a
    reason the real app never hits.
    """

    def return_ok_secure(self, cookie, request) -> bool:
        if super().return_ok_secure(cookie, request):
            return True
        host = urllib.parse.urlsplit(request.full_url).hostname
        return host in ("localhost", "127.0.0.1", "::1")


class Session:
    """One browser-equivalent client: its own cookie jar and CSRF token."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.jar = CookieJar(policy=LocalhostSecurePolicy())
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    @property
    def csrf(self) -> str | None:
        for cookie in self.jar:
            if cookie.name == "agenith_csrf":
                return cookie.value
        return None

    def request(
        self,
        method: str,
        path: str,
        body: Any = None,
        headers: dict[str, str] | None = None,
        base: str = API,
    ) -> tuple[int, Any, dict[str, str]]:
        url = base + path
        data = None
        all_headers = {"Accept": "application/json"}
        if body is not None:
            data = json.dumps(body).encode()
            all_headers["Content-Type"] = "application/json"
        if method not in ("GET", "HEAD") and self.csrf:
            all_headers["X-CSRF-Token"] = self.csrf
        all_headers.update(headers or {})
        req = urllib.request.Request(url, data=data, headers=all_headers, method=method)
        try:
            with self.opener.open(req, timeout=30) as response:
                raw = response.read()
                return response.status, _decode(raw), dict(response.headers)
        except urllib.error.HTTPError as error:
            return error.code, _decode(error.read()), dict(error.headers)

    def get(self, path: str, **kw): return self.request("GET", path, **kw)
    def post(self, path: str, body=None, **kw): return self.request("POST", path, body, **kw)
    def patch(self, path: str, body=None, **kw): return self.request("PATCH", path, body, **kw)
    def put(self, path: str, body=None, **kw): return self.request("PUT", path, body, **kw)
    def delete(self, path: str, body=None, **kw): return self.request("DELETE", path, body, **kw)


def _decode(raw: bytes) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return raw[:400]


@dataclass
class Report:
    feature: str
    passed: list[str] = field(default_factory=list)
    failed: list[tuple[str, str]] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)

    def check(self, label: str, condition: bool, detail: str = "") -> bool:
        if condition:
            self.passed.append(label)
            print(f"  \033[32mPASS\033[0m {label}")
        else:
            self.failed.append((label, detail))
            print(f"  \033[31mFAIL\033[0m {label}\n       {detail}")
        return condition

    def expect_status(self, label: str, actual: int, expected: int | tuple[int, ...], body=None) -> bool:
        want = expected if isinstance(expected, tuple) else (expected,)
        return self.check(
            label, actual in want, f"expected HTTP {'/'.join(map(str, want))}, got {actual}: {body!r}"
        )

    def skip(self, label: str, reason: str) -> None:
        self.skipped.append((label, reason))
        print(f"  \033[33mSKIP\033[0m {label} — {reason}")


def mailpit_search(to: str) -> list[dict]:
    """Messages delivered to `to`, newest first. Empty list if Mailpit is unreachable.

    Mailpit's `to:` query is a tokenized full-text match, not an equality test: on a mailbox
    holding many similar addresses it happily returns a neighbour's message. Taking the token
    out of one of those verifies the *wrong* account, and the caller then fails to log in with
    `email_not_verified` — which reads like a product bug and is not one. Filter on the real
    recipient before handing anything back.
    """
    query = urllib.parse.urlencode({"query": f"to:{to}"})
    try:
        with urllib.request.urlopen(f"{MAILPIT}/api/v1/search?{query}", timeout=10) as response:
            messages = json.loads(response.read()).get("messages", [])
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return []
    wanted = to.strip().lower()
    return [
        message
        for message in messages
        if any(
            (recipient.get("Address") or "").strip().lower() == wanted
            for recipient in (message.get("To") or [])
        )
    ]


def mailpit_body(message_id: str) -> str:
    with urllib.request.urlopen(f"{MAILPIT}/api/v1/message/{message_id}", timeout=10) as response:
        message = json.loads(response.read())
    return (message.get("Text") or "") + "\n" + (message.get("HTML") or "")


def mailpit_purge() -> None:
    req = urllib.request.Request(f"{MAILPIT}/api/v1/messages", method="DELETE")
    try:
        urllib.request.urlopen(req, timeout=10).close()
    except (urllib.error.URLError, TimeoutError):
        pass


def summarize(reports: list[Report]) -> int:
    print("\n" + "=" * 72)
    total_failed = 0
    for report in reports:
        failed = len(report.failed)
        total_failed += failed
        status = "\033[31mFAIL\033[0m" if failed else "\033[32mOK\033[0m"
        extra = f", {len(report.skipped)} skipped" if report.skipped else ""
        print(f"{status:16} {report.feature}: {len(report.passed)} passed, {failed} failed{extra}")
    print("=" * 72)
    if total_failed:
        print(f"\n{total_failed} failing check(s):")
        for report in reports:
            for label, detail in report.failed:
                print(f"  - [{report.feature}] {label}: {detail}")
    return 1 if total_failed else 0


def die(message: str) -> None:
    print(f"\033[31mABORT\033[0m {message}", file=sys.stderr)
    raise SystemExit(2)
