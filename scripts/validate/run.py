#!/usr/bin/env python3
"""Runs the quickstart acceptance scenarios against a live `make dev-up` stack.

    python3 scripts/validate/run.py [feature ...]

With no arguments it runs every registered feature in dependency order. Exit code is non-zero
if any check failed, so this doubles as a smoke gate.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_001_foundation
import check_002_identity
import check_003_tenancy
import check_004_rbac
import check_005_i18n_theme
import check_006_ideas
import check_007_boards_tasks
import check_008_files
import check_009_brainstorm
import check_010_ai_catalog
import check_011_ai_gateway
import check_012_agents
import check_013_approvals
import check_014_memory
import check_015_speckit
import check_016_github
import check_017_notifications
import check_021_observability  # noqa: E402
import check_025_user_lifecycle  # noqa: E402
import check_026_parity  # noqa: E402
import check_027_invitations_tenancy  # noqa: E402
import check_028_brainstorm_lanes
import check_029_board_analysis
import check_030_idea_specification
import check_031_task_plans  # noqa: E402
import check_032_issue_batches  # noqa: E402
import check_033_inbound_sync  # noqa: E402
import check_034_schedule  # noqa: E402
import check_035_gantt  # noqa: E402
import check_036_social_login  # noqa: E402
import check_037_guest  # noqa: E402
import check_038_model_policy  # noqa: E402
import check_044_commit_visibility  # noqa: E402
from harness import Session, die, summarize

FEATURES = {
    "001": check_001_foundation.run,
    "002": check_002_identity.run,
    "003": check_003_tenancy.run,
    "004": check_004_rbac.run,
    "005": check_005_i18n_theme.run,
    "006": check_006_ideas.run,
    "007": check_007_boards_tasks.run,
    "008": check_008_files.run,
    "009": check_009_brainstorm.run,
    "010": check_010_ai_catalog.run,
    "011": check_011_ai_gateway.run,
    "012": check_012_agents.run,
    "013": check_013_approvals.run,
    "014": check_014_memory.run,
    "015": check_015_speckit.run,
    "016": check_016_github.run,
    "017": check_017_notifications.run,
    "021": check_021_observability.run,
    "025": check_025_user_lifecycle.run,
    "026": check_026_parity.run,
    "027": check_027_invitations_tenancy.run,
    "028": check_028_brainstorm_lanes.run,
    "029": check_029_board_analysis.run,
    "030": check_030_idea_specification.run,
    "031": check_031_task_plans.run,
    "032": check_032_issue_batches.run,
    "033": check_033_inbound_sync.run,
    "034": check_034_schedule.run,
    "035": check_035_gantt.run,
    "036": check_036_social_login.run,
    "037": check_037_guest.run,
    "038": check_038_model_policy.run,
    "044": check_044_commit_visibility.run,
}


def clear_rate_limit_windows() -> None:
    """Drop the `auth:*` counters so a re-run is not blocked by the previous one.

    The registration limiter keys on client IP (5 per 15 minutes), so every run after the
    first would otherwise be rejected before it starts. These counters are ephemeral and
    explicitly non-authoritative (Constitution X), so clearing them changes no product state.
    """
    result = subprocess.run(
        ["docker", "compose", "exec", "-T", "redis", "sh", "-c",
         "redis-cli --scan --pattern 'auth:*' | xargs -r redis-cli del"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        print(f"\033[33mWARN\033[0m could not clear rate-limit counters: {result.stderr.strip()}")


def preflight() -> None:
    probe = Session("preflight")
    try:
        status, body, _ = probe.get("/health/ready")
    except OSError as error:
        die(f"API unreachable at http://localhost:8000 — is `make dev-up` running? ({error})")
        return
    if status != 200:
        die(f"/health/ready returned {status}: {body!r} — dependencies are not all up")


def main(argv: list[str]) -> int:
    preflight()
    selected = argv or list(FEATURES)
    unknown = [name for name in selected if name not in FEATURES]
    if unknown:
        die(f"unknown feature(s): {', '.join(unknown)}; known: {', '.join(FEATURES)}")
    suffix = str(int(time.time()))
    reports = []
    context: dict = {}
    for name in selected:
        print(f"\n\033[1m### {name}\033[0m")
        # Per feature, not once per run: the registration limiter is keyed on client IP
        # (5 per 15 minutes), and a full pass registers well past that.
        clear_rate_limit_windows()
        report, produced = FEATURES[name](suffix)
        context.update(produced)
        reports.append(report)
    return summarize(reports)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
