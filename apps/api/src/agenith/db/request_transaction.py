"""Confirma a transação de uma requisição antes de a resposta sair (feature 044).

O commit vivia no teardown da dependência `yield` do FastAPI, e esse teardown roda **depois** de a
resposta ser entregue. Medido em 2026-08-23 com um poller de 2 ms numa conexão persistente
observando a linha enquanto a chamada HTTP corria: 25 de 25 amostras com o dado só visível +0,7 a
+3,3 ms depois de o cliente já ter o `200` (`scripts/validate/g11_commit_timing_probe.py`). O
sintoma que isso produz é uma conta nova que verifica o e-mail, recebe `{"status": "verified"}` e
é recusada no login seguinte.

Confirmar aqui, depois de `await call_next(...)`, inverte a ordem — verificado em isolamento
contra FastAPI 0.141.1 / Starlette 1.6.0 (specs/044-commit-before-response/research.md Q1/Q2).

Os três desfechos saem sem código condicional por endpoint:

- **sucesso**: o middleware vê a resposta e confirma;
- **recusa intencional**: o FastAPI converte `HTTPException` em resposta *antes* de o middleware
  ver o resultado, então uma recusa chega aqui como uma resposta 4xx normal e confirma — é o que
  preserva o evento de auditoria gravado antes da rejeição (FR-003, Constitution XII);
- **falha não tratada**: propaga por `call_next`, e aqui vira rollback (FR-004).

Uma requisição que nunca pediu o banco não tem sessão em `request.state` e não paga nada (FR-006).
"""
from __future__ import annotations

from sqlalchemy.orm import Session as DbSession
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

STATE_ATTRIBUTE = "db"


def _take_session(request: Request) -> DbSession | None:
    """Devolve a sessão da requisição e a remove do estado, para não ser fechada duas vezes."""
    session: DbSession | None = getattr(request.state, STATE_ATTRIBUTE, None)
    if session is not None:
        delattr(request.state, STATE_ATTRIBUTE)
    return session


def _commit(session: DbSession) -> None:
    try:
        session.commit()
    finally:
        session.close()


def _rollback(session: DbSession) -> None:
    try:
        session.rollback()
    finally:
        session.close()


class RequestTransactionMiddleware(BaseHTTPMiddleware):
    """Confirma ou descarta a unidade de trabalho da requisição antes de a resposta seguir."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        try:
            response: Response = await call_next(request)
        except BaseException:
            session = _take_session(request)
            if session is not None:
                # `run_in_threadpool` porque `rollback()` é bloqueante e este middleware é async —
                # é o único ponto do caminho de requisição onde uma chamada síncrona de banco
                # cairia direto no laço de eventos (os endpoints são `def` e o FastAPI já os
                # executa em threadpool).
                await run_in_threadpool(_rollback, session)
            raise

        session = _take_session(request)
        if session is not None:
            # Se o commit falhar, a exceção sobe daqui e vira 500 — o 2xx que a requisição ia
            # enviar não sai (FR-005). É o desfecho mais importante de não errar: uma falha de
            # gravação que ainda respondesse sucesso seria o defeito original de volta, pior.
            await run_in_threadpool(_commit, session)
        return response
