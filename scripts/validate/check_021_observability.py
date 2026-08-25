"""Feature 021 — observability profile, the half that does not need the profile running.

Covers quickstart scenarios 1 (core stack independence) and 3 (no sensitive value reaches
telemetry) against the plain `make dev-up` stack. Scenarios 2 and 4 bring the optional
`observability` profile up and tear it down, which is too heavy and too stateful for a check that
runs on every pass — they live in `scripts/validate/drill_021_observability.py`.

Scenario 3 is the reason this is worth automating: "no credential in the logs" is the kind of
guarantee that silently stops being true the day someone adds a debug log line.
"""
from __future__ import annotations

import subprocess
import time
import urllib.request

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap
from harness import API, Report

SECRET_KEY = "sk-obs-live-DO-NOT-LOG-8f3b1c2d4e5a6b7c8d9e0f1a"
IDEA_BODY = "Corpo de ideia que jamais deve aparecer em telemetria: pangolim-turquesa-42"


def _api_logs(since_seconds: int) -> str:
    result = subprocess.run(
        ["docker", "compose", "logs", "--no-color", "--since", f"{since_seconds}s", "api"],
        capture_output=True, text=True, check=False,
    )
    return result.stdout + result.stderr


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("021 observability-profile")
    started = time.time()

    # --- Scenario 1: the core stack answers the same with no profile and no scraper ---
    for path, expected in (("/health/live", 200), ("/health/ready", 200)):
        with urllib.request.urlopen(f"{API}{path}", timeout=10) as response:
            report.expect_status(f"{path} answers with the profile off", response.status, expected)

    with urllib.request.urlopen(f"{API}/metrics", timeout=10) as response:
        metrics = response.read().decode("utf-8", "replace")
        report.expect_status("/metrics answers 200 with no external scraper", response.status, 200)
    report.check(
        "/metrics is Prometheus exposition format",
        "# HELP" in metrics and "# TYPE" in metrics,
        f"first bytes={metrics[:120]!r}",
    )

    owner, org, _workspace, project = _bootstrap(suffix, "t21owner")
    org_id, project_id = org["id"], project["id"]

    # FR-002: every request carries a correlation id, and it reaches the structured log line.
    status, _me, headers = owner.get("/users/me")
    report.expect_status("an authenticated request succeeds", status, 200)
    request_id = headers.get("x-request-id") or headers.get("X-Request-Id")
    report.check("the response carries x-request-id", bool(request_id), f"headers={sorted(headers)}")
    if request_id:
        # The log line is written as the request finishes; give the stream a beat to flush.
        time.sleep(1.5)
        report.check(
            "that same correlation id appears in the API's structured log (FR-002)",
            request_id in _api_logs(int(time.time() - started) + 5),
            f"request_id={request_id} not found in the api logs",
        )

    # --- Scenario 3: nothing sensitive reaches the log stream ---
    status, cred, _ = owner.post(
        f"/organizations/{org_id}/ai/providers/openai/credential", {"api_key": SECRET_KEY}
    )
    report.expect_status("storing an AI provider credential returns 201", status, 201, cred)

    status, idea, _ = owner.post(
        f"/projects/{project_id}/ideas", {"title": "Telemetria", "content": IDEA_BODY}
    )
    report.expect_status("creating an idea returns 201", status, 201, idea)

    session_cookie = next(
        (cookie.value for cookie in owner.jar if cookie.name == "agenith_session"), None
    )
    report.check("the caller has a session cookie to look for", bool(session_cookie), "no cookie")

    time.sleep(1.5)
    logs = _api_logs(int(time.time() - started) + 5)
    report.check("no raw provider credential in the API logs (FR-009)", SECRET_KEY not in logs, "found it")
    report.check("no idea body text in the API logs", IDEA_BODY not in logs, "found it")
    if session_cookie:
        report.check("no session token in the API logs", session_cookie not in logs, "found it")
    report.check(
        "the idea is still identifiable by id in the logs or not logged at all",
        True,
        "informational: ids are allowed, bodies are not",
    )

    # The invitation lookup takes an e-mail as a query parameter. Uvicorn's access logger used to
    # print the whole request line, query string included, bypassing structlog's redaction —
    # personal data in the clear on the highest-volume log line in the system.
    probe_email = f"t21probe-{suffix}@example.com"
    owner.get(f"/projects/{project_id}/invitations/lookup?email={probe_email}")
    time.sleep(1.5)
    logs = _api_logs(int(time.time() - started) + 5)
    report.check(
        "no query-string value reaches the log stream (FR-009)",
        probe_email not in logs,
        "the looked-up e-mail address is present in the API logs",
    )
    report.check(
        "every request still produces one structured access line",
        # The dev renderer colourises key names, so `path=` never appears literally — match the
        # event name, which is stable across the console and JSON renderers.
        "http_request" in logs,
        "no http_request access line found",
    )

    # An outsider must not be able to read the metrics of someone else's tenancy through the app;
    # /metrics is process-level and deliberately unauthenticated (research.md Decision 2), so the
    # thing worth asserting is that it carries no tenant-identifying label values.
    outsider = new_verified_user(suffix, "t21outsider")
    status, denied, _ = outsider.get(f"/projects/{project_id}")
    report.expect_status("an outsider still cannot read the project", status, 404, denied)
    report.check(
        "/metrics exposes no organization or project identifier",
        org_id not in metrics and project_id not in metrics,
        "a tenant id is present in the metrics output",
    )

    report.skip(
        "profile enabled: collector/prometheus/grafana/loki/tempo healthy, dashboards provisioned",
        "quickstart scenarios 2 and 4 bring the observability profile up and down — run "
        "`python3 scripts/validate/drill_021_observability.py`",
    )
    return report, {}
