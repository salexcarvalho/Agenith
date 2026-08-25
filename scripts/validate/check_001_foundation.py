"""Feature 001 — foundation infra: health semantics, env isolation, fail-fast secrets.

Covers scenarios 2, 4 and 5 of `specs/001-foundation-monorepo-infra/quickstart.md`. Scenario 1
is implied by the stack being up at all, scenario 3 is a browser check and scenario 6 is CI.

Scenario 2 is destructive on purpose: it stops Redis to prove `/health/ready` degrades while
`/health/live` does not. Redis is always restarted and waited on before this check returns; if
it does not come back the check fails loudly rather than poisoning every later feature.
"""
from __future__ import annotations

import subprocess
import time
import urllib.error
import urllib.request

from harness import API, Report, Session


def _compose(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["docker", "compose", *args], capture_output=True, text=True, check=False
    )


def _wait_ready(timeout: float = 90.0) -> bool:
    probe = Session("001-wait")
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if probe.get("/health/ready")[0] == 200:
                return True
        except OSError:
            pass
        time.sleep(2)
    return False


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("001 foundation-monorepo-infra")
    probe = Session("t1probe")

    # --- Scenario 2: liveness and readiness are different questions ---
    status, live, _ = probe.get("/health/live")
    report.expect_status("/health/live returns 200", status, 200, live)
    status, ready, _ = probe.get("/health/ready")
    report.expect_status("/health/ready returns 200 with every dependency up", status, 200, ready)
    checks = (ready or {}).get("checks", {}) if isinstance(ready, dict) else {}
    report.check(
        "readiness names database, redis and storage",
        {"database", "redis", "storage"} <= set(checks),
        f"checks={checks!r}",
    )

    stopped = _compose("stop", "redis")
    if stopped.returncode != 0:
        report.skip(
            "readiness degrades when Redis is down",
            f"could not stop the redis container: {stopped.stderr.strip()[:200]}",
        )
    else:
        try:
            # The API caches nothing here, but give the check a moment to observe the outage.
            time.sleep(2)
            status, degraded, _ = probe.get("/health/ready")
            report.expect_status("/health/ready answers 503 while Redis is down", status, 503, degraded)
            body = degraded if isinstance(degraded, dict) else {}
            report.check(
                "the degraded payload names redis as the failing dependency",
                (body.get("checks") or {}).get("redis") == "error"
                and body.get("status") == "degraded",
                f"body={body!r}",
            )
            status, still_live, _ = probe.get("/health/live")
            report.expect_status(
                "/health/live stays 200 — liveness is not readiness", status, 200, still_live
            )
        finally:
            started = _compose("start", "redis")
            report.check(
                "redis restarted",
                started.returncode == 0,
                f"stderr={started.stderr.strip()[:200]}",
            )
            report.check(
                "the stack returns to ready after Redis comes back",
                _wait_ready(),
                "/health/ready never returned 200 again — later features would fail spuriously",
            )

    # --- Scenario 4: every environment overlay renders ---
    for overlay, env_file in (
        ("docker-compose.staging.yml", ".env.staging.example"),
        ("docker-compose.homolog.yml", ".env.homolog.example"),
        ("docker-compose.prod.yml", ".env.prod.example"),
    ):
        rendered = subprocess.run(
            ["docker", "compose", "-f", "docker-compose.yml", "-f", overlay,
             "--env-file", env_file, "config"],
            capture_output=True, text=True, check=False,
        )
        report.check(
            f"{overlay} renders with {env_file}",
            rendered.returncode == 0,
            f"stderr={rendered.stderr.strip()[:300]}",
        )
        if overlay == "docker-compose.prod.yml" and rendered.returncode == 0:
            report.check(
                "the production overlay mounts no application source (FR-002 of 022)",
                "type: bind" not in rendered.stdout,
                "a bind mount is present in the rendered production config",
            )

    # --- Scenario 5: a missing guarded secret fails fast ---
    missing = subprocess.run(
        ["docker", "compose", "--env-file", "/dev/null", "-f", "docker-compose.yml", "config"],
        capture_output=True, text=True, check=False,
    )
    report.check(
        "compose refuses to render without the guarded secrets (FR-010)",
        missing.returncode != 0 and "is missing a value" in (missing.stderr + missing.stdout),
        f"rc={missing.returncode} stderr={missing.stderr.strip()[:300]}",
    )

    # The OpenAPI document is the contract the web and mobile clients are generated against.
    try:
        with urllib.request.urlopen(f"{API}/openapi.json", timeout=15) as response:
            reachable = response.status == 200
    except (urllib.error.URLError, TimeoutError):
        reachable = False
    report.check("the OpenAPI document is served", reachable, "GET /openapi.json failed")

    return report, {}
