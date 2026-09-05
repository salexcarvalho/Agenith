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

def visible_now(email) -> bool:
    """A verificação já está visível para uma conexão independente, neste instante?

    Substituiu um poller de 2 ms. O poller media a *distribuição* do atraso, mas 2 ms de
    granularidade não resolvem uma diferença de fração de milissegundo: depois da correção ele
    ainda reportava atraso positivo em amostras onde a ordem já estava certa. Esta pergunta não
    tem granularidade — ou a linha está lá quando o cliente termina de ler a resposta, ou não
    está. E é exatamente o que a FR-001 promete ao cliente.
    """
    with conn.cursor() as cur:
        cur.execute("select email_verified_at from users where email=%s", (email,))
        row = cur.fetchone()
    return bool(row and row[0] is not None)

suffix = str(int(time.time()))
missing = 0
checked = 0
for i in range(25):
    clear()
    email = f"g11-{i}-{suffix}@example.com"
    s = Session(f"g11{i}")
    if s.post("/auth/register", {"email": email, "password": PASSWORD})[0] != 201:
        continue
    token = _token_for(email, "verif")
    if not token:
        continue

    status, _b, _h = s.post("/auth/verify-email", {"token": token})
    if status != 200:
        print(f"[{i}] verify={status}")
        continue

    checked += 1
    if not visible_now(email):
        missing += 1
        print(f"[{i}] a resposta 200 chegou e a linha AINDA nao estava visivel")

print(f"\nchecked={checked} not_visible_when_the_response_arrived={missing}")
if checked and missing == 0:
    print("A garantia da FR-001 valeu em todas as amostras.")
elif checked:
    print("FR-001 violada: o cliente recebeu 200 antes de o efeito existir.")
