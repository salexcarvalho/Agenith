# Implementation Plan: Commit Before Response

**Branch**: `044-commit-before-response` | **Date**: 2026-08-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/044-commit-before-response/spec.md`

## Summary

Nenhuma resposta 2xx pode sair antes de a transação que ela representa estar durável. Hoje o commit
acontece no teardown da dependência `yield`, que roda **depois** de a resposta ser entregue — medido
25/25 (+0,7 a +3,3 ms).

A abordagem, escolhida por experimento e não por leitura de documentação (ver
[research.md](./research.md)): mover o commit para um `BaseHTTPMiddleware` que confirma depois de
`await call_next(...)` e antes de a resposta seguir. `get_db` deixa de ser dependência `yield` e
passa a guardar a sessão em `request.state`, mantendo intactos os 175 pontos de
`Depends(get_db)`.

O comportamento hoje deliberado sobrevive de graça: uma `HTTPException` já vira resposta antes de o
middleware ver o resultado, então a recusa intencional commita e a trilha de auditoria fica; uma
exceção não tratada propaga e o middleware faz rollback.

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: FastAPI 0.141.1, Starlette 1.6.0, SQLAlchemy 2.0.52 (sessão síncrona)

**Storage**: PostgreSQL 17 via `psycopg`; a feature muda **quando** o commit acontece, não onde os
dados vivem

**Testing**: pytest (932 testes hoje, contra Postgres real), `scripts/validate/run.py` (547 checks
contra a stack viva), `scripts/validate/g11_commit_timing_probe.py` (o instrumento de medição)

**Target Platform**: Linux, self-hosted por Docker Compose

**Project Type**: modular monolith — API FastAPI, web React, mobile Expo. Esta feature toca
**apenas** `apps/api`

**Performance Goals**: requisições somente-leitura sem custo adicional perceptível; commit fora do
laço de eventos

**Constraints**: nenhuma mudança de contrato público; comportamento em `HTTPException` preservado;
a garantia não pode depender de o autor de um endpoint novo lembrar de aplicá-la

**Scale/Scope**: 175 pontos de `Depends(get_db)`; 154 endpoints no OpenAPI; a mudança de código fica
em duas funções e um arquivo de middleware

## Constitution Check

*GATE: verificado antes da Phase 0 e revisto após a Phase 1.*

| Princípio | Situação |
|---|---|
| V. API-first | **PASS** — nenhum caminho, status ou corpo muda. A feature corrige quando o efeito da resposta se torna real, não o que ela diz. |
| VI. Modular monolith | **PASS** — a fronteira de transação passa a ser infraestrutura da borda HTTP, no lugar de estar espalhada. Nada vira serviço. |
| VII. Domínio não depende de vendor | **PASS** — nenhuma camada de domínio ou aplicação muda; elas continuam recebendo uma sessão. |
| X. Migration-first | **N/A** — sem mudança de schema. |
| XI. Segurança por padrão | **PASS** — não afeta segredos, autenticação nem autorização. Corrige um caso em que o login legítimo era recusado. |
| XII. Auditabilidade | **RISCO CONTROLADO** — é o princípio em jogo. A leitura ingênua "erro, então desfaz tudo" apagaria o evento de auditoria de uma recusa intencional. A FR-003 fixa isso como requisito e o desfecho está verificado em [research.md](./research.md) Q3. |
| XVI. Portões antes da conclusão | **PASS** — a suíte inteira, o harness e o E2E rodam sobre o novo caminho; `check_044_commit_visibility.py` deixa de ser inconclusivo e passa a aprovar ou reprovar. |
| XVII. Contratos retrocompatíveis | **PASS, com ADR** — não há quebra de contrato, mas a fronteira de transação é decisão de arquitetura e a FR-008 exige o ADR. |

Nenhuma violação a justificar. A seção **Complexity Tracking** foi removida por não ter conteúdo.

## Project Structure

### Documentation (this feature)

```text
specs/044-commit-before-response/
├── plan.md              # Este arquivo
├── spec.md              # O quê e por quê
├── research.md          # Phase 0 — as decisões, cada uma com o experimento que a sustenta
├── data-model.md        # Phase 1 — o ciclo de vida da unidade de trabalho
├── quickstart.md        # Phase 1 — como validar que funciona
├── contracts/
│   └── transaction-boundary.md   # A garantia, e o que acontece em cada desfecho
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 — criado por /speckit-tasks, não por este comando
```

### Source Code (repository root)

```text
apps/api/src/agenith/
├── db/
│   └── request_transaction.py     # NOVO — o middleware que confirma antes da resposta
├── identity/api/dependencies.py   # `get_db` deixa de ser `yield`; guarda a sessão em request.state
└── main.py                        # registra o middleware por dentro do CorrelationIdMiddleware

apps/api/tests/
└── db/
    └── test_commit_before_response.py   # NOVO — os quatro desfechos e a ordenação

scripts/validate/
└── check_044_commit_visibility.py  # existente: hoje reporta a medição como inconclusiva,
                                    # passa a aprovar/reprovar
docs/adr/
└── 00NN-transaction-boundary.md    # NOVO — exigido pela FR-008
```

**Structure Decision**: a mudança é inteiramente de `apps/api`. O middleware nasce em
`agenith/db/`, junto de `session.py`, e não em `identity/` — a fronteira de transação é
infraestrutura de banco, não de identidade. Que `get_db` viva hoje em
`identity/api/dependencies.py` é um acidente histórico que esta feature **não** vai corrigir de
passagem: mover uma dependência usada em 175 pontos é uma mudança independente e ruidosa, que
merece o próprio commit se alguém decidir fazê-la.

Web e mobile não mudam. Nenhum contrato muda, então o cliente gerado não muda.

## Riscos e como cada um é fechado

| Risco | Fechamento |
|---|---|
| Recusa intencional deixa de persistir a auditoria (Constitution XII) | Verificado em research.md Q3; vira teste dos quatro desfechos e é asserido pela suíte de identidade que já cobre auditoria de rate limit |
| Commit bloqueante no laço de eventos | `run_in_threadpool` (research.md Q5) |
| Alguma requisição depende de trabalho posterior à resposta | Verificado: zero `BackgroundTask` em `apps/api/src` |
| Resposta em streaming quebra o `BaseHTTPMiddleware` | Verificado: zero respostas de streaming. Se surgir uma, a direção C do research.md é o caminho |
| Regressão silenciosa em algum dos 175 pontos | Os 932 testes rodam contra o novo caminho, mais 547 checks vivos e 3 jornadas E2E |
| A ordenação volta a inverter no futuro | `check_044_commit_visibility.py` mede a cada execução do harness, que agora roda no CI |
