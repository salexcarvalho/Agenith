"""Tight measurement of the G11 ordering — run it with the API venv, against `make dev-up`:

    apps/api/.venv/bin/python scripts/validate/g11_commit_timing_probe.py

This is the precise instrument; `check_044_commit_visibility.py` is the coarse one that runs
inside the harness on every pass (it polls through `docker compose exec`, which inflates the
number). Recorded result on 2026-08-23: 25/25 samples visible AFTER the response, +0.7 to +3.3 ms.

Is `verify-email` committing after the response is sent?

Polls the users row from a persistent psycopg connection every 2ms while the HTTP call runs,
so the measurement is not dominated by process startup the way `docker compose exec psql` was.
"""
import os
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psycopg
from check_002_identity import PASSWORD, _token_for
from harness import Session

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DSN = "postgresql://agenith:{}@localhost:5432/agenith"

def pg_password():
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "postgres", "printenv", "POSTGRES_PASSWORD"],
        cwd=ROOT, capture_output=True, text=True,
    ).stdout.strip()

def clear():
    subprocess.run(
        ["docker", "compose", "exec", "-T", "redis", "sh", "-c",
         "redis-cli --scan --pattern 'auth:*' | xargs -r redis-cli del"],
        cwd=ROOT, capture_output=True,
    )

conn = psycopg.connect(DSN.format(pg_password()), autocommit=True)

def first_visible(email, stop_evt, out):
    """Timestamp at which the verified column first becomes non-NULL."""
    with conn.cursor() as cur:
        while not stop_evt.is_set():
            cur.execute("select email_verified_at from users where email=%s", (email,))
            row = cur.fetchone()
            if row and row[0] is not None:
                out.append(time.monotonic())
                return
            time.sleep(0.002)

suffix = str(int(time.time()))
late = 0
samples = []
for i in range(25):
    clear()
    email = f"g11-{i}-{suffix}@example.com"
    s = Session(f"g11{i}")
    if s.post("/auth/register", {"email": email, "password": PASSWORD})[0] != 201:
        continue
    token = _token_for(email, "verif")
    if not token:
        continue

    out, stop = [], threading.Event()
    watcher = threading.Thread(target=first_visible, args=(email, stop, out), daemon=True)
    watcher.start()
    status, _b, _h = s.post("/auth/verify-email", {"token": token})
    response_at = time.monotonic()
    watcher.join(timeout=5)
    stop.set()
    if status != 200 or not out:
        print(f"[{i}] verify={status} visible={bool(out)}")
        continue
    delta_ms = (out[0] - response_at) * 1000
    samples.append(delta_ms)
    if delta_ms > 0:
        late += 1
        print(f"[{i}] row became visible {delta_ms:+.1f} ms AFTER the 200 response")

print(f"\nsamples={len(samples)} visible_after_response={late}")
if samples:
    samples.sort()
    print(
        f"min={samples[0]:+.1f}ms "
        f"median={samples[len(samples) // 2]:+.1f}ms "
        f"max={samples[-1]:+.1f}ms"
    )
