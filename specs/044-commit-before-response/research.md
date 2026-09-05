# Phase 0 — Research: Commit Before Response

Nada aqui é inferido da documentação dos frameworks. Cada decisão abaixo saiu de um experimento
executado contra as versões que este repositório realmente usa: **FastAPI 0.141.1, Starlette 1.6.0,
SQLAlchemy 2.0.52**.

## Q1 — O commit acontece mesmo depois da resposta sair?

Um app mínimo com a mesma forma do nosso (dependência `yield` que commita no teardown), com um
espião no ponto em que os bytes saem em direção ao cliente:

```
--- forma A: commit no teardown da dependência (hoje) ---
  1. dep:open
  2. endpoint:write
  3. >>> RESPONSE LEAVES <<<
  4. COMMIT (dep teardown)
  5. dep:close
```

**Decisão**: confirmado, e agora isolado do produto. A inversão não depende de nada do Agenith —
é a ordem que o FastAPI dá a qualquer dependência `yield` que commita no teardown. Combina com a
medição de ponta a ponta que motivou a feature (25/25 amostras, +0,7 a +3,3 ms).

## Q2 — Qual das três direções candidatas coloca o commit antes da resposta?

Mesmo experimento, mesmas condições, três formas:

```
--- forma B: BaseHTTPMiddleware, depois de `await call_next(...)` ---
  1. dep:open
  2. endpoint:write
  3. COMMIT (after call_next)
  4. >>> RESPONSE LEAVES <<<

--- forma C: middleware ASGI puro, em `http.response.start` ---
  1. dep:open
  2. endpoint:write
  3. COMMIT (on response.start)
  4. >>> RESPONSE LEAVES <<<
```

**Decisão**: **forma B**, `BaseHTTPMiddleware`.

**Rationale**: B e C resolvem igualmente bem. B ganha por três motivos concretos:

1. É o padrão que o repositório já usa — `CorrelationIdMiddleware` é um `BaseHTTPMiddleware`. Uma
   segunda peça na mesma forma é mais fácil de ler e de manter do que uma peça ASGI crua ao lado.
2. As duas ressalvas conhecidas do `BaseHTTPMiddleware` — respostas em streaming e
   `BackgroundTasks` — **não existem neste código**. Verificado: zero ocorrências de
   `BackgroundTask` em `apps/api/src`, e zero respostas de streaming. (`FileResponse` em
   `files/api/router.py` é um modelo Pydantic com o mesmo nome, não a resposta do Starlette.)
3. C só é mais preciso quando o corpo é transmitido em partes, que é justamente o caso que não
   ocorre aqui.

**Alternatives considered**:

- **Forma C, middleware ASGI puro**: commita exatamente no primeiro byte, sem a máquina do
  `BaseHTTPMiddleware`. Vantagem real, mas sobre um caso que este código não tem. Fica registrada
  como a direção a adotar **se** algum endpoint passar a transmitir resposta em partes.
- **Commit explícito por caso de uso**: correto e sem mágica, mas são **175 pontos com
  `Depends(get_db)`**. Pior: um endpoint novo que esquecer o commit não falha em lugar nenhum — o
  portão passaria a ser a memória do autor, o que a FR-002 proíbe explicitamente.

## Q3 — A garantia sobrevive aos três desfechos de uma requisição?

O risco real de mexer em fronteira de transação é a leitura ingênua "erro, então desfaz tudo", que
apagaria a trilha de auditoria das recusas intencionais. Experimento com os quatro desfechos:

```
--- /ok -> 200 ---                    --- /refused -> 429 (HTTPException) ---
  1. session created                    1. session created
  2. write                              2. audit write before refusal
  3. middleware sees status 200         3. middleware sees status 429
  4. COMMIT                             4. COMMIT
  5. close                              5. close

--- /boom -> 500 (não tratada) ---    --- /readonly -> 200 ---
  1. session created                    1. no session touched
  2. partial write
  3. middleware sees unhandled exception
  4. ROLLBACK
  5. close
```

**Decisão**: o desenho satisfaz FR-001, FR-003, FR-004 e FR-006 sem código condicional por
endpoint.

**Rationale**: o FastAPI converte `HTTPException` em resposta **antes** de o middleware ver o
resultado, então uma recusa intencional chega ao middleware como uma resposta 4xx normal e commita
— exatamente o comportamento deliberado de hoje. Uma exceção não tratada, ao contrário, propaga
por `call_next` e o middleware faz rollback. E uma requisição que nunca pede o banco não cria
sessão nenhuma, então não paga nada.

## Q4 — Como a sessão chega da dependência até o middleware?

`get_db` hoje cria a própria sessão e a fecha no teardown. Para o middleware confirmá-la, ela
precisa viver no escopo da requisição.

**Decisão**: `get_db` passa a receber `Request`, guardar a sessão em `request.state.db` e
devolvê-la — deixa de ser dependência `yield`. Verificado no experimento: uma dependência comum
escrevendo em `request.state` é visível para o `BaseHTTPMiddleware` que a envolve.

**Rationale**: a assinatura pública não muda. Os **175 `Depends(get_db)`** continuam idênticos, e
os repositórios que recebem `db: DbSession = Depends(get_db)` também. A mudança fica contida em uma
função e uma peça de middleware.

**Alternatives considered**: criar a sessão no próprio middleware para toda requisição. Rejeitado
pela FR-006 — a maioria das requisições só lê, e abrir conexão para todas seria pagar por algo que
não se usa.

## Q5 — O commit é síncrono. Isso trava o laço de eventos?

`Session.commit()` do SQLAlchemy é bloqueante, e o middleware é `async`.

**Decisão**: o commit e o rollback rodam via `starlette.concurrency.run_in_threadpool`.

**Rationale**: os endpoints deste projeto são funções `def` síncronas, que o FastAPI já executa em
threadpool — o middleware é o único ponto onde uma chamada bloqueante cairia direto no laço de
eventos. Um commit local custa poucos milissegundos, mas multiplicado por toda requisição de
escrita, no laço, vira contenção sob carga.

**Alternatives considered**: commitar direto no `async`. Mais simples e provavelmente imperceptível
em desenvolvimento; rejeitado porque a degradação apareceria só sob carga, que é onde ninguém quer
descobrir.

## Q6 — Qual a ordem entre esta peça e o `CorrelationIdMiddleware`?

**Decisão**: a nova peça fica **por dentro** do `CorrelationIdMiddleware`.

**Rationale**: o `CorrelationIdMiddleware` liga o `request_id` ao contexto de log e emite a linha
`http_request` no fim. Deixando a transação por dentro, um erro no próprio commit ainda acontece
com o `request_id` ligado e aparece na linha de acesso daquela requisição. Ao contrário, o commit
ficaria fora do contexto de log e a falha seria órfã.

## Q7 — O que fica de fora do alcance do middleware?

Verificado quem cria sessão sem passar por `get_db`:

- `main.py` (lifespan de inicialização) e `health/router.py` — criam e gerenciam a própria sessão,
  fora do ciclo de requisição. Não são afetados.
- `agenith/worker.py` — hoje é heartbeat, não abre transação.

**Decisão**: nenhuma mudança nesses pontos. A garantia é sobre requisições HTTP, que é onde o
contrato "recebi 2xx, então foi gravado" existe.
