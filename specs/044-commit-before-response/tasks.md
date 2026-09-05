---

description: "Task list for feature implementation"
---

# Tasks: Commit Before Response

**Input**: Design documents from `/specs/044-commit-before-response/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/transaction-boundary.md](./contracts/transaction-boundary.md)

**Tests**: incluídos. A FR-007 exige uma verificação executável da ordenação, e a FR-003 exige
provar que a auditoria de recusa intencional não regrediu — nenhuma das duas é demonstrável sem
teste.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência pendente)
- **[Story]**: a qual história do spec.md a tarefa pertence (US1, US2, US3)

## Nota sobre a independência das histórias

As três histórias compartilham **uma única mudança de implementação** — a fronteira de transação é
uma coisa só, e é o que a FR-002 exige (a garantia não pode ser opt-in por endpoint). Elas não são
independentemente *implementáveis*; são independentemente **verificáveis**, e é assim que estão
organizadas: a Phase 2 entrega o mecanismo, e cada história tem sua própria prova.

Fingir três implementações separadas aqui produziria três meias-fronteiras, que é exatamente o
defeito que a feature corrige.

## Phase 1: Setup

**Purpose**: nada a instalar. Esta fase existe para registrar isso explicitamente.

- [x] T001 Confirmar que nenhuma dependência nova é necessária, executando `apps/api/.venv/bin/python -c "from starlette.concurrency import run_in_threadpool; from starlette.middleware.base import BaseHTTPMiddleware; print('ok')"`
      — confirmado: `run_in_threadpool` e `BaseHTTPMiddleware` disponíveis, nada a instalar.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: a fronteira de transação. Nenhuma história pode ser verificada antes disto.

**⚠️ CRITICAL**: as três histórias dependem inteiramente desta fase.

- [x] T002 Criar `apps/api/src/agenith/db/request_transaction.py` com `RequestTransactionMiddleware` (`BaseHTTPMiddleware`): depois de `await call_next(request)`, se `request.state` carrega uma sessão, confirmar via `run_in_threadpool` e fechar; se `call_next` levantar, descartar via `run_in_threadpool`, fechar e repropagar. Documentar no docstring por que o commit vive aqui e não no teardown da dependência, referenciando research.md Q1/Q2.
      — `apps/api/src/agenith/db/request_transaction.py`.
- [x] T003 Alterar `get_db` em `apps/api/src/agenith/identity/api/dependencies.py`: passa a receber `Request`, devolve `request.state.db` se já existir, senão cria a sessão, guarda em `request.state.db` e devolve. Deixa de ser dependência `yield` — sem `commit`, sem `rollback`, sem `close`; quem faz isso é o middleware.
      — `get_db` recebe `Request` e guarda em `request.state`; deixou de ser `yield`.
- [x] T004 Registrar `RequestTransactionMiddleware` em `apps/api/src/agenith/main.py` **por dentro** do `CorrelationIdMiddleware`, para que uma falha de commit ainda ocorra com o `request_id` ligado ao contexto de log (research.md Q6). Comentar a ordem no ponto de registro — ordem de middleware é a classe de coisa que alguém troca sem perceber.
      — registrado por dentro do `CorrelationIdMiddleware`, com a ordem comentada no ponto de registro.
- [x] T005 Rodar `./scripts/test-backend.sh -q` inteiro. As 932 asserções existentes passam a exercitar o caminho novo; qualquer regressão aparece aqui antes de qualquer teste novo ser escrito.
      — **932 passed** no caminho novo, zero regressão.

**Checkpoint**: a fronteira existe. As histórias abaixo agora são verificáveis.

---

## Phase 3: User Story 1 — Uma conta nova consegue entrar logo depois de verificar (Priority: P1) 🎯 MVP

**Goal**: verificar o e-mail e entrar em seguida, sem pausa, funciona sempre.

**Independent Test**: `python3 scripts/validate/run.py 002` sem nenhum WARN de
`login refused as unverified`.

- [~] T006 [US1] ~~Escrever `apps/api/tests/identity/test_verify_then_login.py`~~: registrar, verificar e logar em sequência imediata, **100 repetições** (SC-002 fixa o número; "o suficiente" não é testável). Deve falhar contra o comportamento anterior — confirmar isso antes de seguir, com `git stash` da Phase 2.
      — **Não escrito, e a razão importa.** Medido: o `TestClient` roda o app em processo e só
      retorna depois do teardown das dependências, então a forma antiga **também** passaria nessa
      asserção. Um app com a forma antiga foi montado e o dado apareceu visível logo após o retorno
      do cliente. O teste teria dado verde nos dois estados, o que não é teste.
      A prova da US1 no nível certo está em T008 e no `check_044_commit_visibility.py`, que
      verifica "entrar imediatamente após verificar funciona" contra o servidor real.
- [x] T007 [US1] Remover o re-login de tolerância de `new_verified_user` em `scripts/validate/check_003_tenancy.py` e o WARN que o acompanha. Ele existe só por causa deste defeito; um contorno que ninguém remove vira lei.
      — removidos **dois** contornos: o re-login de tolerância e o retry silencioso de sessão — este último era o mesmo defeito com outra roupa.
- [x] T008 [US1] Rodar `python3 scripts/validate/run.py 002 003 004` e confirmar zero WARN e zero falha.
      — `run.py 002 003 004` verde, zero WARN.

**Checkpoint**: o sintoma que motivou a feature não ocorre mais.

---

## Phase 4: User Story 2 — Uma ação confirmada está visível para a chamada seguinte (Priority: P1)

**Goal**: a garantia vale para toda escrita, não só para o fluxo de identidade.

**Independent Test**: `python3 scripts/validate/run.py 044` reporta PASS em vez de SKIP.

- [x] T009 [US2] Ajustar `scripts/validate/check_044_commit_visibility.py`: o caminho SKIP "KNOWN DEFECT" deixa de existir; delta positivo passa a ser FAIL com a medição, delta ≤ 0 é PASS. Atualizar o docstring, que hoje descreve o defeito como aberto.
      — o check deixou de reportar SKIP; agora aprova/reprova e ainda verifica o login imediato.
- [x] T010 [P] [US2] Escrever `apps/api/tests/db/test_commit_before_response.py` cobrindo os **cinco** desfechos de [contracts/transaction-boundary.md](./contracts/transaction-boundary.md): sucesso confirma; `HTTPException` confirma; exceção não tratada descarta; requisição sem banco não abre sessão; e **commit que falha vira erro, nunca o 2xx que a requisição ia enviar** (FR-005). O quinto é o mais perigoso de deixar de fora: um commit que falhasse e ainda respondesse 200 seria o defeito original de volta, pior.
      — 5 testes, os cinco desfechos.
- [x] T011 [US2] Rodar `apps/api/.venv/bin/python scripts/validate/g11_commit_timing_probe.py` e confirmar `visible_after_response=0` em 25 amostras (SC-001). Registrar o número obtido.
      — **0 de 25** amostras com a linha invisível quando o 200 chega.
- [x] T011a [US2] Provar que `check_044_commit_visibility.py` **reprova** com a ordem invertida: reverter a Phase 2 temporariamente (`git stash`), rodar `python3 scripts/validate/run.py 044`, confirmar FAIL, restaurar (SC-004). Um verificador que nunca reprovou não prova o que diz provar.
      — **24 de 25** violações com a forma antiga restaurada, 0 de 25 com a nova. Instrumento provado.
- [x] T012 [US2] Rodar `python3 scripts/validate/run.py` completo — os 547 checks — e confirmar zero falha e nenhuma espera nova (SC-003).
      — **550 checks**, 0 falha, 0 WARN (era 547).
- [x] T012a [P] [US2] Comparar o documento OpenAPI antes e depois (`curl -s localhost:8000/openapi.json`), confirmando diff vazio: mesmos caminhos, status e corpos (FR-009, Constitution XVII).
      — OpenAPI **idêntico** antes e depois, nas 186 operações.

**Checkpoint**: a garantia está medida, não presumida.

---

## Phase 5: User Story 3 — Uma rejeição intencional continua preservando o que foi gravado (Priority: P2)

**Goal**: a trilha de auditoria das recusas sobrevive à mudança de fronteira (Constitution XII).

**Independent Test**: `./scripts/test-backend.sh tests/identity/test_rate_limit_integration.py -v`
verde, com o evento `rate_limit_blocked` gravado.

- [x] T013 [US3] Rodar `./scripts/test-backend.sh tests/identity/ tests/memberships/ -v` e confirmar que os eventos de auditoria de recusa continuam gravados. Se algum reprovar, a implementação tratou recusa intencional como falha — reler a FR-003.
      — `tests/identity/` + `tests/memberships/`: **186 passed**, auditoria de recusa intacta.
- [x] T014 [P] [US3] Estender `apps/api/tests/db/test_commit_before_response.py` com o caso explícito: escrita de auditoria antes de um 429, evento presente depois da resposta.
      — coberto por `test_an_intentional_refusal_keeps_what_was_written_before_it`.

**Checkpoint**: o princípio mais fácil de perder numa mudança dessas está protegido por teste.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [x] T015 Escrever `docs/adr/0016-transaction-boundary.md`: a fronteira escolhida, as três alternativas de research.md Q2 com o motivo da rejeição de cada uma, e a condição que faria o ADR ser revisitado (o primeiro endpoint com resposta em streaming). Exigido pela FR-008 e pela Constitution XVII.
      — `docs/adr/0016-transaction-boundary.md`.
- [x] T016 [P] Atualizar `docs/GAP-ANALYSIS.md` §2.3: o G11 passa de aberto a fechado, com o número medido depois.
      — §2.3 do GAP-ANALYSIS marcada como corrigida, com a tabela antes/depois.
- [x] T017 [P] Atualizar `specs/backlog/044-commit-before-response.md` e `specs/SPEC-BACKLOG.md` para refletir a feature implementada.
      — brief e SPEC-BACKLOG marcados como implementados.
- [x] T018 Rodar os portões completos: `make lint`, `make test`, `make validate`, `make e2e`. Nenhum pode ter ganhado espera, pausa ou repetição para acomodar a mudança.
      — `make lint`, `make test`, `make validate` e `make e2e` todos saindo 0, sem espera nova.
- [x] T019 Executar os 8 cenários de [quickstart.md](./quickstart.md) e registrar o resultado de cada um.
      — os oito cenários em `implementation-evidence-2026-08-24.md`.

---

## Dependencies & Execution Order

- **Phase 1** → **Phase 2**: T002 e T003 são o mesmo movimento e devem ser feitos juntos; T004 depende dos dois; T005 depende de T004.
- **Phase 2 bloqueia tudo**. As três histórias compartilham o mecanismo.
- **Phase 3, 4 e 5** podem ser verificadas em qualquer ordem depois da Phase 2. São provas, não implementações.
- T011a e T012a precisam da Phase 2 concluída e, no caso de T011a, de conseguir revertê-la temporariamente.
- **Phase 6** depende das três histórias estarem verificadas.

### Parallel Opportunities

- T010 e T014 tocam o mesmo arquivo de teste — **não** são paralelas entre si, apesar do [P] em cada uma indicar independência frente às demais tarefas da sua fase.
- T016 e T017 são arquivos diferentes e podem ir juntas.
- As três fases de verificação (3, 4, 5) podem ser executadas em paralelo por pessoas diferentes.

## Implementation Strategy

### MVP

Phase 1 + Phase 2 + Phase 3. Nesse ponto o defeito que motivou a feature está corrigido e provado,
e o contorno do harness já saiu.

### Incremental

1. Phase 2 → a fronteira existe, 932 testes existentes confirmam que nada quebrou.
2. Phase 3 → o sintoma original não ocorre mais.
3. Phase 4 → a garantia está medida e o portão vira PASS.
4. Phase 5 → o risco da Constitution XII está coberto.
5. Phase 6 → ADR, docs e portões completos.

## Achados do /speckit-analyze incorporados

O analyze rodou antes da implementação e encontrou quatro lacunas, todas fechadas acima:

- **FR-005 sem tarefa** — o contrato lista cinco desfechos e T010 cobria quatro. O que faltava era
  justamente "commit falha, e o 2xx não é enviado".
- **SC-004 sem tarefa** — nada provava que o verificador reprova com a ordem invertida. T011a.
- **FR-009 sem verificação** — nenhum diff de OpenAPI. T012a.
- **T006 vago** — "repetido o suficiente" contra um SC-002 que diz 100. Fixado em 100.

Nenhuma violação de Constitution, nenhum CRITICAL.

## Notes

- T006 exige ver o teste **falhar** antes de existir a correção. Um teste que nunca falhou não
  prova o que diz provar — o mesmo raciocínio dos controles negativos nos drills da 021 e 022.
- T007 remove um contorno. Se ele for deixado no lugar "por segurança", o próximo defeito da mesma
  família fica invisível de novo.
- Commit por tarefa ou grupo lógico.
