# Quickstart: Commit Before Response

Como provar que a garantia vale. Cada cenário tem um resultado esperado **antes** e **depois** da
implementação — um cenário que passa nos dois estados não prova nada.

## Prerequisites

- Stack viva: `make dev-up`
- `apps/api/.venv` instalado (`pip install -e '.[dev]'`)

## Cenário 1 — A ordenação, medida

O instrumento preciso. Um poller de 2 ms numa conexão persistente observa a linha enquanto a
chamada HTTP corre.

```bash
apps/api/.venv/bin/python scripts/validate/g11_commit_timing_probe.py
```

**Antes**: `samples=25 visible_after_response=25`, com a linha aparecendo +0,7 a +3,3 ms **depois**
da resposta.

**Depois (esperado)**: `visible_after_response=0`. Nenhuma amostra pode inverter — é a SC-001.

## Cenário 2 — A mesma medição, no portão

```bash
python3 scripts/validate/run.py 044
```

**Antes**: `SKIP` carregando o número medido, porque o defeito é conhecido e rastreado.

**Depois (esperado)**: `PASS` em "commit lands before the response is delivered". A conversão de
SKIP para PASS é o critério de aceite da FR-007.

## Cenário 3 — Verificar o e-mail e entrar em seguida

O sintoma que motivou a feature.

```bash
python3 scripts/validate/run.py 002 003 004
```

**Antes**: passa quase sempre, e ocasionalmente imprime

```
WARN <email>: login refused as unverified right after a 200 from /auth/verify-email
```

**Depois (esperado)**: nenhum WARN, em nenhuma execução. O `new_verified_user` do harness pode
então perder o re-login de tolerância que existe só por causa deste defeito — se ele passar a ser
desnecessário, remova-o: um contorno que ninguém remove vira lei.

## Cenário 4 — Os quatro desfechos

```bash
./scripts/test-backend.sh tests/db/test_commit_before_response.py -v
```

Esperado, conforme [contracts/transaction-boundary.md](./contracts/transaction-boundary.md):

- sucesso → confirmado antes de a resposta sair;
- `HTTPException` → confirmado, **a auditoria da recusa sobrevive**;
- exceção não tratada → descartado;
- requisição que não tocou o banco → nenhuma sessão aberta.

## Cenário 5 — A auditoria de recusa intencional não regrediu

O caso que mais facilmente se perde numa mudança de fronteira de transação.

```bash
./scripts/test-backend.sh tests/identity/test_rate_limit_integration.py -v
```

**Esperado**: o evento `rate_limit_blocked` continua gravado depois da recusa. Se esse teste
reprovar, a implementação está tratando recusa intencional como falha — leia a FR-003 de novo.

## Cenário 6 — Nada mais quebrou

```bash
make test        # 932 backend, 321 web, 62 mobile
make validate    # 547 checks contra a stack viva
make e2e         # 3 jornadas de navegador
```

**Esperado**: tudo verde, **sem nenhuma espera, pausa ou repetição adicionada** para acomodar a
mudança (SC-003). Se algum teste precisou de um `sleep` novo, a garantia não está valendo.

## Cenário 7 — Requisição somente-leitura não paga por isso

```bash
apps/api/.venv/bin/python scripts/validate/g11_commit_timing_probe.py   # referência de latência
curl -s -o /dev/null -w '%{time_total}\n' http://localhost:8000/health/live
```

**Esperado**: sem degradação perceptível (SC-006). `/health/live` não toca o banco e não deve abrir
sessão nenhuma.

## Cenário 8 — O ADR existe

```bash
ls docs/adr/ | grep -i transaction
```

**Esperado**: um ADR registrando a fronteira escolhida, as alternativas e o porquê (FR-008,
Constitution XVII). Sem ele a feature não está pronta, por mais verde que esteja a suíte.
