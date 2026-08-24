# ADR-0016 — A transação de uma requisição é confirmada antes de a resposta sair

**Status:** Aceito (feature 044) · **Relacionado:** 001 (fundação), 002 (identidade), Constitution XII e XVII

## Contexto

`get_db` chamava `db.commit()` no teardown da dependência `yield` do FastAPI. Esse teardown roda
**depois** de a resposta ser entregue ao cliente, então um cliente rápido o bastante lia a própria
escrita como ainda não aplicada.

Medido, não suposto. Com a forma antiga, lendo a linha de uma conexão independente no instante em
que a resposta chegava: **24 de 25 amostras** com o dado ainda invisível. O sintoma no produto era
`POST /auth/verify-email` responder `200 {"status": "verified"}` e um `POST /auth/login` imediato
ser recusado com `403 email_not_verified` — a primeira coisa que toda conta nova faz. O mesmo
mecanismo explicava um `401 not_authenticated` esporádico: o login gravava a linha de sessão e
respondia antes de ela estar visível.

Não era um defeito de um endpoint. Era a fronteira de transação de todos os ~150 endpoints que
gravam, com 175 pontos de `Depends(get_db)`.

Uma medição anterior, por poller de 2 ms, chegou a sugerir que a correção não tinha funcionado
(23 de 25 ainda "invertidas"). Era limite do instrumento: 2 ms não resolvem uma diferença de fração
de milissegundo. A pergunta binária — a linha está lá quando a resposta chega? — não tem esse
problema, e é literalmente o que se promete ao cliente.

## Decisão

Um `BaseHTTPMiddleware` (`agenith/db/request_transaction.py`) confirma ou descarta a unidade de
trabalho da requisição depois de `await call_next(...)` e antes de a resposta seguir. `get_db`
deixa de ser dependência `yield`: guarda a sessão em `request.state` e a devolve, sem confirmar,
descartar ou fechar.

O middleware é registrado **por dentro** do `CorrelationIdMiddleware`, para que uma falha de commit
ainda ocorra com o `request_id` ligado ao contexto de log.

Commit e rollback rodam via `run_in_threadpool`: são chamadas bloqueantes, e este é o único ponto
do caminho de requisição onde cairiam direto no laço de eventos — os endpoints são `def` e o
FastAPI já os executa em threadpool.

Os desfechos saem sem código condicional por endpoint:

| Desfecho | Escritas | Por quê |
|---|---|---|
| 2xx | confirmadas | a garantia |
| `HTTPException` (4xx) | **confirmadas** | o FastAPI a converte em resposta antes de o middleware ver o resultado, então uma recusa deliberada chega como resposta normal — é o que preserva o evento de auditoria gravado antes dela (Constitution XII) |
| exceção não tratada | descartadas | propaga por `call_next` |
| falha ao confirmar | descartadas, e o 2xx não sai | uma gravação que falhasse e ainda respondesse sucesso seria o defeito original de volta, pior |
| requisição que não pediu o banco | nenhuma sessão aberta | a maioria só lê |

## Alternativas rejeitadas

**Middleware ASGI puro, confirmando em `http.response.start`.** Igualmente correto, e mais preciso:
confirma exatamente no primeiro byte. Rejeitado porque a vantagem só aparece com resposta
transmitida em partes, e não há nenhuma neste código (verificado: zero respostas de streaming,
zero `BackgroundTasks`). O `BaseHTTPMiddleware` é a forma que o repositório já usa no
`CorrelationIdMiddleware`. **Esta é a decisão a revisitar** no dia em que o primeiro endpoint
passar a transmitir resposta em partes.

**Commit explícito em cada caso de uso.** Correto e sem indireção, mas são 175 pontos de chamada —
e, pior, um endpoint novo que esquecesse o commit não falharia em lugar nenhum. O portão passaria
a ser a memória de quem escreve, que é exatamente o que a feature precisa eliminar.

## Consequências

- Nenhuma mudança de contrato público. Verificado: o documento OpenAPI é **idêntico** antes e
  depois, nas 186 operações (Constitution XVII).
- Camadas de domínio e aplicação intocadas — continuam recebendo uma sessão e não sabem quem
  confirma.
- Dois contornos saíram do harness: o re-login de tolerância após verificar e o retry silencioso de
  sessão. Ambos existiam por causa deste defeito. Um contorno que ninguém remove vira lei.
- `scripts/validate/check_044_commit_visibility.py` mede a ordenação a cada execução do harness, que
  roda no CI. `scripts/validate/g11_commit_timing_probe.py` é o instrumento preciso, e foi
  negativo-controlado: 24/25 violações com a forma antiga, 0/25 com a nova.
- `get_db` continua morando em `identity/api/dependencies.py`, apesar de fronteira de transação ser
  infraestrutura de banco. Mover uma dependência usada em 175 pontos é mudança independente e
  ruidosa; não foi de carona nesta.
