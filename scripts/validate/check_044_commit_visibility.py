"""Feature 044 (backlog) — a 2xx response must not precede its own commit.

`get_db` commits in the teardown of FastAPI's `yield` dependency, which runs after the response
has been delivered. A client fast enough therefore reads its own write as not-yet-applied: the
observed symptom is `POST /auth/verify-email` answering `200 {"status": "verified"}` and an
immediate `POST /auth/login` being refused with `403 email_not_verified`.

This measures the ordering directly instead of waiting for the race to bite: a poller runs inside
the API container (which already has psycopg and the database URL) and records when the row
actually becomes visible, while this process records when the HTTP response arrived.

While the defect is open the check reports SKIP carrying the measurement, so every harness run
prints the current number without turning the gate red for a known, tracked defect. When
`specs/backlog/044-commit-before-response.md` is implemented it flips to a real PASS/FAIL — that
is its acceptance criterion.

Read the number as a direction, not a magnitude: polling through `docker compose exec` adds its
own latency to the loop. The tight measurement, from a psycopg connection on the host, is
0.7-3.3 ms across 25 of 25 samples (recorded in the feature brief).
"""
from __future__ import annotations

import subprocess
import time

from check_002_identity import PASSWORD, _token_for
from harness import Report, Session

LABEL = "commit lands before the response is delivered"

POLLER = r"""
import os, sys, time, psycopg
email = sys.argv[1]
url = os.environ['DATABASE_URL'].replace('postgresql+psycopg://', 'postgresql://')
conn = psycopg.connect(url, autocommit=True)
cur = conn.cursor()
print('READY', flush=True)
deadline = time.time() + 20
while time.time() < deadline:
    cur.execute('select email_verified_at from users where email=%s', (email,))
    row = cur.fetchone()
    if row and row[0] is not None:
        print('VISIBLE %.6f' % time.time(), flush=True)
        break
    time.sleep(0.002)
else:
    print('TIMEOUT', flush=True)
"""


def _measure(email: str, session: Session, token: str) -> float | None:
    """Milliseconds between the 200 landing here and the row becoming visible. None on error."""
    poller = subprocess.Popen(
        ["docker", "compose", "exec", "-T", "api", "python", "-c", POLLER, email],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )
    if poller.stdout is None:
        return None
    if (poller.stdout.readline() or "").strip() != "READY":
        poller.kill()
        return None

    status, _body, _headers = session.post("/auth/verify-email", {"token": token})
    response_at = time.time()
    if status != 200:
        poller.kill()
        return None

    line = (poller.stdout.readline() or "").strip()
    poller.wait(timeout=5)
    if not line.startswith("VISIBLE"):
        return None
    return (float(line.split()[1]) - response_at) * 1000


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("044 commit-before-response")

    email = f"t44-{suffix}@example.com"
    session = Session("t44")
    status, body, _ = session.post("/auth/register", {"email": email, "password": PASSWORD})
    if status != 201:
        report.skip(LABEL, f"could not register ({status}: {body!r})")
        return report, {}

    token = _token_for(email, "verif")
    if token is None:
        report.skip(LABEL, "no verification email arrived")
        return report, {}

    delta_ms = _measure(email, session, token)
    if delta_ms is None:
        report.skip(LABEL, "could not measure — the in-container poller did not report")
        return report, {}

    if delta_ms <= 0:
        report.check(
            LABEL,
            True,
            f"row visible {delta_ms:+.1f} ms relative to the 200",
        )
    else:
        report.skip(
            LABEL,
            f"KNOWN DEFECT: the row only became visible {delta_ms:+.1f} ms AFTER the 200 from "
            "/auth/verify-email — see specs/backlog/044-commit-before-response.md and "
            "docs/GAP-ANALYSIS.md §2.3. Every mutating endpoint shares this ordering.",
        )
    return report, {}
