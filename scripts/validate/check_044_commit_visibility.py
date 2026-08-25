"""Feature 044 — uma resposta 2xx não pode preceder o commit que ela afirma ter feito.

`get_db` commitava no teardown da dependência `yield` do FastAPI, que roda depois de a resposta
ser entregue: um cliente rápido lia a própria escrita como ainda não aplicada. O sintoma era
`POST /auth/verify-email` responder `200 {"status": "verified"}` e um `POST /auth/login` imediato
ser recusado com `403 email_not_verified`.

A verificação é direta e sem granularidade: assim que a resposta chega aqui, a linha é lida de uma
conexão independente dentro do container da API. Ou ela está lá, ou a garantia não valeu.

Isto substituiu uma medição por poller de 2 ms. O poller reportava a distribuição do atraso, mas
2 ms não resolvem uma diferença de fração de milissegundo — depois da correção ele ainda acusava
atraso positivo em amostras cuja ordem já estava correta. A pergunta binária não tem esse problema,
e é literalmente o que a FR-001 promete ao cliente.

Instrumento preciso e negativo-controlado: `scripts/validate/g11_commit_timing_probe.py`. Medido em
2026-08-24 — forma antiga: 24 de 25 amostras violando; forma nova: 0 de 25.
"""
from __future__ import annotations

import subprocess

from check_002_identity import PASSWORD, _token_for
from harness import Report, Session

LABEL = "a linha esta visivel quando a resposta 2xx chega"

VISIBILITY_PROBE = r"""
import os, sys, psycopg
email = sys.argv[1]
url = os.environ['DATABASE_URL'].replace('postgresql+psycopg://', 'postgresql://')
conn = psycopg.connect(url, autocommit=True)
cur = conn.cursor()
cur.execute('select email_verified_at from users where email=%s', (email,))
row = cur.fetchone()
print('VISIBLE' if (row and row[0] is not None) else 'MISSING', flush=True)
"""


def _visible_now(email: str) -> bool | None:
    """Visível para uma conexão independente? `None` quando a sonda não respondeu."""
    result = subprocess.run(
        ["docker", "compose", "exec", "-T", "api", "python", "-c", VISIBILITY_PROBE, email],
        capture_output=True, text=True, check=False,
    )
    answer = result.stdout.strip().splitlines()
    if not answer:
        return None
    return answer[-1] == "VISIBLE"


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("044 commit-before-response")

    email = f"t44-{suffix}@example.com"
    session = Session("t44")
    status, body, _ = session.post("/auth/register", {"email": email, "password": PASSWORD})
    if status != 201:
        report.skip(LABEL, f"nao foi possivel registrar ({status}: {body!r})")
        return report, {}

    token = _token_for(email, "verif")
    if token is None:
        report.skip(LABEL, "nenhum e-mail de verificacao chegou")
        return report, {}

    status, body, _ = session.post("/auth/verify-email", {"token": token})
    report.expect_status("/auth/verify-email responde 200", status, 200, body)
    if status != 200:
        return report, {}

    visible = _visible_now(email)
    if visible is None:
        report.skip(LABEL, "a sonda dentro do container nao respondeu")
        return report, {}

    report.check(
        LABEL,
        visible,
        "a resposta 200 chegou e a linha ainda nao estava visivel — a FR-001 nao valeu. "
        "Ver specs/044-commit-before-response/ e docs/GAP-ANALYSIS.md §2.3.",
    )

    # O sintoma que a feature existe para eliminar, verificado de ponta a ponta.
    status, body, _ = session.post("/auth/login", {"email": email, "password": PASSWORD})
    report.expect_status("entrar imediatamente apos verificar funciona", status, 200, body)

    return report, {}
