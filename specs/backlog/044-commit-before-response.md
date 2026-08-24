# 044 — Commit Before Response

**Planned SpecKit name:** `044-commit-before-response`  
**Status:** IMPLEMENTADA em 2026-08-24 → `specs/044-commit-before-response/`, ADR-0016  
**Priority:** P1 — corrida no primeiro login de toda conta nova

## Problema (medido, não inferido)

`get_db` (`apps/api/src/agenith/identity/api/dependencies.py`) chama `db.commit()` no *teardown*
da dependência `yield` do FastAPI. Esse teardown roda **depois** de a resposta ser entregue, então
um cliente rápido o bastante lê o próprio 2xx antes de a transação estar visível.

Medido em 2026-08-23 contra a stack de desenvolvimento, com um poller de 2 ms numa conexão psycopg
persistente observando a linha enquanto a chamada HTTP corria:

```
samples=25 visible_after_response=25
min=+0.7ms median=+2.1ms max=+3.3ms
```

25 de 25: a linha só ficou visível **depois** de o cliente já ter o `200 {"status": "verified"}`.

Sintoma observado em execuções reais do `scripts/validate/run.py`:
`POST /auth/verify-email` responde 200 e um `POST /auth/login` imediato é recusado com
`403 email_not_verified`; o mesmo login 300 ms depois passa, e `email_verified_at` no banco está
correto. Descartados com evidência: token errado, linha duplicada de usuário, token reaproveitado
e o caminho de retry do rate limiter.

## Escopo

Não é um bug de um endpoint. É a fronteira de transação de **todos** os ~150 endpoints mutantes:
qualquer resposta 2xx pode preceder o commit que ela afirma ter feito. Atinge o SPA, o app mobile
e qualquer integração que encadeie duas chamadas.

## Dependências

- `001-foundation-monorepo-infra`
- `002-identity-authentication`

## In scope

- Garantir que nenhuma resposta 2xx saia antes do commit correspondente.
- Preservar o comportamento atual de `HTTPException`: escritas feitas antes de uma rejeição
  intencional (evento de auditoria antes de um 429, por exemplo) continuam persistidas.
- ADR registrando a fronteira de transação escolhida.
- Teste de regressão que falha com o comportamento atual (ver abaixo).

## Non-goals

- Mudar o modelo de sessão/pool para async.
- Introduzir unidade de trabalho explícita em cada caso de uso.
- Qualquer mudança de contrato de API.

## Direções candidatas (a spec decide)

1. **Middleware Starlette** — sessão criada no middleware, `commit()` depois de `await call_next()`
   e antes de a resposta ser devolvida; `get_db` passa a ler de `request.state`.
2. **`APIRoute` customizada** — o handler roda, commita, e só então a resposta é construída.
3. **Commit explícito no caso de uso** — correto, porém espalhado por ~150 endpoints e fácil de
   esquecer num endpoint novo; o gate teria de ser um teste, não uma convenção.

Nas três, o teste de aceitação é o mesmo e já existe.

## Acceptance baseline

- [ ] `apps/api/tests/identity/test_commit_before_response.py` passa sem `xfail`
- [ ] Uma varredura equivalente sobre outro endpoint mutante mostra a mesma ordem
- [ ] O caminho `HTTPException` continua persistindo escritas anteriores (teste existente verde)
- [ ] ADR novo em `docs/adr/` descrevendo a fronteira

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `044-commit-before-response` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `docs/GAP-ANALYSIS.md` (§2.3, G11)
e este feature brief. A medição que motiva a feature já existe e está reproduzida no brief.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de
especificação orientado a requisitos e comportamento, avalie as três direções candidatas com o
custo de regressão de cada uma, e destaque o que precisa de decisão humana — especialmente o
comportamento em `HTTPException`, que hoje é deliberado.

Depois da minha revisão, eu executarei `/speckit.specify`.
```
