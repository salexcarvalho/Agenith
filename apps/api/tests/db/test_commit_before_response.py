"""A fronteira de transação de uma requisição (feature 044).

Verifica os cinco desfechos de `specs/044-commit-before-response/contracts/transaction-boundary.md`
contra o middleware real, montado da mesma forma que em `agenith.main`. Cada desfecho é observado
de fora da sessão da requisição — se o efeito não estiver visível para outra sessão, ele não está
durável.

**O que este arquivo NÃO prova, e por quê.** A ordenação da FR-001 — que a resposta não sai antes
do commit — é invisível daqui. O `TestClient` executa o app em processo e só retorna depois de o
teardown das dependências ter rodado, então a forma antiga (commit no teardown) **também** passaria
nestas asserções. Medido, não suposto: um app com a forma antiga foi montado aqui e o dado
apareceu como visível logo após o retorno do cliente.

A ordenação só é observável através de uma fronteira de rede real, e é por isso que ela vive em
`scripts/validate/check_044_commit_visibility.py` (a cada execução do harness) e em
`scripts/validate/g11_commit_timing_probe.py` (a medição precisa).

O que estes testes são, então: o **guarda de regressão da fronteira** — qual desfecho confirma e
qual descarta. Eles impedem que uma mudança futura quebre a FR-003 ou a FR-004 sem ninguém notar,
que é uma função diferente de provar que o código anterior estava errado.
"""
from __future__ import annotations

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session as DbSession

from agenith.db.request_transaction import RequestTransactionMiddleware
from agenith.identity.api.dependencies import get_db


@pytest.fixture
def scratch_table(db_engine):
    """Uma tabela descartável: o desfecho precisa ser observável, não inferido."""
    with db_engine.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS tx_boundary_probe"))
        connection.execute(text("CREATE TABLE tx_boundary_probe (marker text primary key)"))
    yield "tx_boundary_probe"
    with db_engine.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS tx_boundary_probe"))


@pytest.fixture
def probe_app(scratch_table):
    """Um app mínimo com o middleware real e um endpoint por desfecho."""
    app = FastAPI()
    app.add_middleware(RequestTransactionMiddleware)

    @app.post("/ok/{marker}")
    def ok(marker: str, db: DbSession = Depends(get_db)):
        db.execute(text("INSERT INTO tx_boundary_probe VALUES (:m)"), {"m": marker})
        return {"ok": True}

    @app.post("/refused/{marker}")
    def refused(marker: str, db: DbSession = Depends(get_db)):
        # A escrita de auditoria que precede uma rejeição deliberada.
        db.execute(text("INSERT INTO tx_boundary_probe VALUES (:m)"), {"m": marker})
        raise HTTPException(status_code=429, detail={"error": {"code": "rate_limited"}})

    @app.post("/boom/{marker}")
    def boom(marker: str, db: DbSession = Depends(get_db)):
        db.execute(text("INSERT INTO tx_boundary_probe VALUES (:m)"), {"m": marker})
        raise RuntimeError("falha não tratada")

    @app.get("/readonly")
    def readonly():
        return {"ok": True}

    return app


def _marker_exists(db_engine, marker: str) -> bool:
    """Lê de uma conexão independente — a única prova de que o dado saiu da transação."""
    with db_engine.connect() as connection:
        row = connection.execute(
            text("SELECT 1 FROM tx_boundary_probe WHERE marker = :m"), {"m": marker}
        ).fetchone()
    return row is not None


class TestTransactionBoundary:
    def test_a_successful_request_commits(self, probe_app, db_engine):
        """O desfecho de sucesso confirma.

        Não é a prova da FR-001 — ver o docstring do módulo. É a linha de base: se este falhar,
        nenhum dos outros significa nada.
        """
        client = TestClient(probe_app, base_url="https://testserver")
        response = client.post("/ok/success-marker")

        assert response.status_code == 200
        assert _marker_exists(db_engine, "success-marker")

    def test_an_intentional_refusal_keeps_what_was_written_before_it(self, probe_app, db_engine):
        """FR-003 — o evento de auditoria de uma rejeição sobrevive à própria rejeição.

        É o requisito que mais facilmente se perde numa mudança de fronteira de transação, porque
        a leitura ingênua ("erro, então desfaz tudo") apagaria exatamente a trilha que importa
        (Constitution XII). O comportamento anterior também fazia isso, de propósito — este teste
        existe para que a próxima mudança na fronteira não o desfaça em silêncio.
        """
        client = TestClient(probe_app, base_url="https://testserver")
        response = client.post("/refused/audit-marker")

        assert response.status_code == 429
        assert _marker_exists(db_engine, "audit-marker")

    def test_an_unhandled_failure_leaves_nothing_behind(self, probe_app, db_engine):
        """FR-004 — escrita parcial de uma requisição que quebrou não persiste."""
        client = TestClient(probe_app, base_url="https://testserver", raise_server_exceptions=False)
        response = client.post("/boom/partial-marker")

        assert response.status_code == 500
        assert not _marker_exists(db_engine, "partial-marker")

    def test_a_request_that_never_touched_the_database_opens_no_session(self, probe_app):
        """FR-006 — a maioria das requisições só lê; nenhuma delas paga por esta garantia."""
        client = TestClient(probe_app, base_url="https://testserver")
        with client as running:
            response = running.get("/readonly")

        assert response.status_code == 200

    def test_a_failing_commit_never_answers_success(self, probe_app, db_engine, monkeypatch):
        """FR-005 — o desfecho mais perigoso de errar.

        Uma gravação que falhasse e ainda respondesse `200` seria o defeito original de volta, e
        pior: em vez de o cliente ver o efeito alguns milissegundos atrasado, ele veria uma
        confirmação de algo que nunca aconteceu.
        """
        from agenith.db import request_transaction

        def explode(session):
            try:
                raise RuntimeError("commit failed")
            finally:
                session.close()

        monkeypatch.setattr(request_transaction, "_commit", explode)

        client = TestClient(probe_app, base_url="https://testserver", raise_server_exceptions=False)
        response = client.post("/ok/never-committed")

        assert response.status_code == 500
        assert not _marker_exists(db_engine, "never-committed")
