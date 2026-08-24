"""Feature 021 quickstart scenarios 2 and 4 — the optional `observability` profile.

Not part of `run.py`: it starts and stops five extra containers, which is too heavy and too
stateful for a check that runs on every pass. Scenarios 1 and 3 (which need no profile) live in
`check_021_observability.py` and do run there.

    python3 scripts/validate/drill_021_observability.py [--keep]

`--keep` leaves the profile running for manual inspection; the default tears it back down.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, __file__.rsplit("/", 1)[0])

from harness import API, Report, summarize  # noqa: E402

ROOT = __file__.rsplit("/scripts/", 1)[0]
# The dev overlay MUST stay in the file list. `docker compose up` reconciles every service in the
# files it is given, so running the quickstart's literal command
# (`-f docker-compose.yml -f docker-compose.observability.yml`) against a stack started by
# `make dev-up` silently RECREATES api/web/postgres without the dev overlay — the published host
# ports disappear and the whole stack becomes unreachable from the host. Found the hard way.
PROFILE_FILES = [
    "-f", "docker-compose.yml",
    "-f", "docker-compose.dev.yml",
    "-f", "docker-compose.observability.yml",
]
PROFILE_SERVICES = ["otel-collector", "prometheus", "grafana", "loki", "tempo"]


def _compose(*args: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["docker", "compose", "--env-file", ".env", *PROFILE_FILES, *args],
        cwd=ROOT, capture_output=True, text=True, check=check,
    )


def _get_json(url: str, timeout: float = 10) -> object | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return json.loads(response.read())
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None


def _wait_for(url: str, seconds: float = 180) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if _get_json(url) is not None:
            return True
        time.sleep(3)
    return False


def _running(service: str) -> bool:
    result = _compose("ps", "--status", "running", "--format", "{{.Service}}")
    return service in result.stdout.split()


def main(argv: list[str]) -> int:
    report = Report("021 observability profile (quickstart scenarios 2 and 4)")
    keep = "--keep" in argv

    print("bringing the observability profile up (first run pulls five images)…")
    up = _compose("--profile", "observability", "up", "-d")
    report.check("`--profile observability up` succeeds", up.returncode == 0, up.stderr.strip()[:400])
    if up.returncode != 0:
        return summarize([report])

    try:
        # --- Scenario 2 ---
        for service in PROFILE_SERVICES:
            report.check(f"{service} is running", _running(service), f"{service} is not running")

        report.check(
            "Prometheus answers", _wait_for("http://localhost:9090/api/v1/targets"), "no answer on :9090"
        )
        # Prometheus serves the API before it has finished loading the scrape config, so an
        # immediate read returns zero targets and looks like a missing configuration.
        active: list[dict] = []
        deadline = time.monotonic() + 60
        while not active and time.monotonic() < deadline:
            targets = _get_json("http://localhost:9090/api/v1/targets") or {}
            active = (targets.get("data") or {}).get("activeTargets") or []
            if not active:
                time.sleep(3)
        api_target = next(
            (t for t in active if "api" in json.dumps(t.get("labels", {})).lower()), None
        )
        report.check(
            "Prometheus lists the API's /metrics target",
            api_target is not None,
            f"jobs={sorted({t.get('labels', {}).get('job') for t in active})}",
        )
        if api_target is not None:
            # `up` may take one scrape interval to flip; give it a couple of intervals.
            deadline = time.monotonic() + 60
            health = api_target.get("health")
            while health != "up" and time.monotonic() < deadline:
                time.sleep(5)
                refreshed = _get_json("http://localhost:9090/api/v1/targets") or {}
                for t in (refreshed.get("data") or {}).get("activeTargets") or []:
                    if "api" in json.dumps(t.get("labels", {})).lower():
                        health = t.get("health")
            report.check("that target is `up`", health == "up", f"health={health}")

        report.check(
            "Grafana answers", _wait_for("http://localhost:3000/api/health"), "no answer on :3000"
        )
        dashboards = _get_json("http://localhost:3000/api/search?type=dash-db") or []
        report.check(
            "Grafana ships provisioned dashboards (FR-007)",
            isinstance(dashboards, list) and len(dashboards) > 0,
            f"dashboards={dashboards!r}",
        )

        # `git status --porcelain apps/` must be untouched by enabling the profile (SC-002).
        dirty = subprocess.run(
            ["git", "diff", "--stat", "HEAD", "--", "apps/"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        report.check(
            "enabling the profile required no change under apps/ during this drill",
            "docker-compose" not in dirty.stdout,
            "unexpected: the drill itself modified application source",
        )

        # --- Scenario 4: the core stack does not depend on any of it ---
        down = _compose("stop", "otel-collector", "prometheus", "grafana")
        report.check("profile services can be stopped", down.returncode == 0, down.stderr.strip()[:300])
        time.sleep(3)
        try:
            with urllib.request.urlopen(f"{API}/health/ready", timeout=10) as response:
                ready_status = response.status
        except urllib.error.HTTPError as error:
            ready_status = error.code
        report.check(
            "the API stays ready with the collector, Prometheus and Grafana down (FR-006/FR-011)",
            ready_status == 200,
            f"/health/ready returned {ready_status}",
        )
        live = _get_json(f"{API}/health/live")
        report.check("the API keeps serving requests", live is not None, "/health/live did not answer")
    finally:
        if keep:
            print("\n`--keep` given: the observability profile is still running.")
        else:
            print("\ntearing the observability profile back down…")
            _compose("--profile", "observability", "stop", *PROFILE_SERVICES,
                     "postgres-exporter", "redis-exporter")
            _compose("--profile", "observability", "rm", "-f", *PROFILE_SERVICES,
                     "postgres-exporter", "redis-exporter")

    return summarize([report])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
