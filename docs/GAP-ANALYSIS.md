# Análise de lacunas — spec × implementação

**Execução desta auditoria**: 2026-08-23, branch `main` (limpa, sincronizada com `origin/main`),
stack `make dev-up` no ar. Tudo abaixo foi **executado**, não inferido.

## 1. Estado verificado

| Portão | Comando | Resultado |
|---|---|---|
| Backend | `./scripts/test-backend.sh` (Postgres do Compose, base `agenith_test`) | **929 passed** em 3m33s |
| Backend lint | `ruff check .` | limpo |
| Backend tipos | `mypy .` | limpo, 670 arquivos |
| Web | `npx vitest run` | **320 passed** / 91 arquivos (314 + 6 de a11y) |
| Web tipos | `tsc --noEmit` | limpo |
| Web lint | `eslint .` | limpo — 0 erros, 0 avisos |
| Mobile | `npm test` | **62 passed** / 36 suítes |
| Mobile tipos | `tsc --noEmit` | limpo |
| Mobile lint | `eslint .` | limpo — 0 erros, 0 avisos |
| Quickstarts vivos | `python3 scripts/validate/run.py` | **529 passed, 0 failed, 23 skipped** em 31 features (era 441/27) |
| Stack | `docker compose ps` | api/mailpit/postgres/redis/rustfs healthy; web 200; 154 endpoints no OpenAPI |

Conclusão: **o produto sobe e funciona**. Nenhum defeito funcional foi encontrado nesta rodada.

## 2. Defeito encontrado e corrigido nesta sessão

**Suítes de teste flakeiam sob contenção de CPU.** Rodando o Jest do mobile em paralelo com um
`docker compose build`, 5 das 36 suítes falharam (`__tests__/tasks/move.test.ts` e outras) por
estouro do timeout padrão de 5s do `waitFor`; sozinha, a mesma suíte passa 62/62. Runner de CI é
exatamente esse cenário de máquina carregada.

- `apps/mobile/jest.config.js` → `testTimeout: 20000`
- `apps/web/vitest.config.ts` → `testTimeout: 20000`, `hookTimeout: 20000`

Reexecutado após a mudança: web 314/314, mobile 62/62.

## 2.1 Flake observado no harness (mitigado, não silenciado)

Numa execução completa, `009 brainstorm-web` falhou uma única vez em
"an unrelated user gets 404, not 403, reading the canvas" com `401 not_authenticated` — um usuário
recém-criado cuja primeira chamada autenticada não valeu. Não reproduziu isolado (`run.py 009`),
nem em `run.py 001 009`, nem na execução completa seguinte (529/529). Sessão vive no Postgres, não
no Redis, e nada naquele trecho revoga sessão de outro usuário.

**Explicado em 2026-08-23**: era o G11 (§2.3) com outra roupa. `POST /auth/login` grava a linha de
sessão e responde; a requisição seguinte lê `agenith_session` e não encontra a linha ainda —
`401 not_authenticated`. Mesmo usuário (`t9outsider`), mesma ordenação commit-depois-da-resposta.
A execução do harness de 2026-08-23 pegou exatamente esse usuário disparando o WARN novo do G11.

`new_verified_user` passou a provar que a sessão autentica antes de devolvê-la (`GET /users/me`,
com um re-login de tentativa única). Um gate que falha de forma invisível é pior que um que falha
alto: se o problema voltar, agora estoura com mensagem própria em vez de virar um 404-esperado
virando 401.

## 2.2 Segundo defeito de harness (corrigido)

Numa execução do `run.py` logo depois da suíte Playwright, `004` morreu com
`could not sign t4owner-…@example.com in (403: email_not_verified)` — depois de o `verify-email`
ter respondido 200. A causa não é o produto: o `to:` do Mailpit é busca full-text tokenizada, não
igualdade. Com a caixa cheia (o E2E acrescentou dezenas de mensagens), a busca devolvia a mensagem
de um endereço vizinho, o harness pegava **o token de outra conta**, verificava a conta errada, e
a conta certa continuava não verificada.

`harness.mailpit_search` e o `mailToken` do Playwright passam a filtrar pelo destinatário exato
antes de devolver qualquer coisa.

## 2.3 G11 — **CORRIGIDO em 2026-08-24** (feature 044)

**`/auth/verify-email` responde `200 {"status": "verified"}` antes de a verificação estar
visível.** Reproduzido duas vezes durante execuções completas do harness, com evidência:

```
could not sign t25successor-…@example.com in (403: {'error': {'code': 'email_not_verified'}})
RETRIED_REGISTER=False  TOKEN='<redigido>'  MSGS=1
LOGIN_AFTER_300MS=200
```

O token foi redigido acima: era de uma conta descartável e já consumido, mas o `secret-scan` o
sinalizou pela forma, e com razão — a checagem não sabe que ele não valia nada. Um waiver seria a
ferramenta errada para um achado que dá para simplesmente remover.

O que está descartado, com evidência: token errado (o token do e-mail era exatamente o usado, e a
mensagem estava endereçada à conta certa), linha duplicada de usuário (`select count(*)` = 1),
token reaproveitado (uma linha em `email_verification_tokens`, `used_at` preenchido) e o caminho
de retry do limiter (`RETRIED_REGISTER=False`). No banco, `email_verified_at` fica correto.

**Impacto**: é a primeira coisa que toda conta nova faz — verificar o e-mail e entrar. Sob
latência baixa entre as duas chamadas, o usuário recebe "verificado" e em seguida é recusado.

**Mecanismo — provado em 2026-08-23**. `get_db`
(`apps/api/src/agenith/identity/api/dependencies.py`) dá `commit()` no *teardown* da dependência
`yield` do FastAPI, e esse teardown roda depois de a resposta ser entregue. A primeira tentativa
de provar falhou porque lia a linha via `docker compose exec psql`, cujo round-trip já é maior que
a janela. Com um poller de 2 ms numa conexão psycopg persistente no host, medindo enquanto a
chamada HTTP corre:

```
samples=25 visible_after_response=25
min=+0.7ms median=+2.1ms max=+3.3ms
```

**25 de 25**: a linha só ficou visível depois de o cliente já ter o `200 {"status": "verified"}`.
Não é específico deste endpoint — é a fronteira de transação de todos os ~150 endpoints mutantes.

**Correção**: `specs/044-commit-before-response/` — spec, plano, contrato e ADR-0016. Um
`BaseHTTPMiddleware` confirma a unidade de trabalho depois de `await call_next(...)` e antes de a
resposta seguir; `get_db` deixa de ser dependência `yield` e guarda a sessão em `request.state`.

**Resultado medido em 2026-08-24**, com um instrumento novo e negativo-controlado:

| | forma antiga | forma nova |
|---|---|---|
| linha invisível quando o 200 chega | **24 de 25** | **0 de 25** |

O instrumento anterior (poller de 2 ms) chegou a sugerir que a correção não tinha funcionado — 23
de 25 ainda "invertidas". Era limite de resolução: 2 ms não medem uma diferença de fração de
milissegundo. A pergunta binária — a linha está lá quando a resposta chega? — não tem granularidade,
e é literalmente o que se promete ao cliente. Trocado.

Dois contornos saíram do harness junto: o re-login de tolerância depois de verificar e o retry
silencioso de sessão. Ambos existiam por causa deste defeito. Um contorno que ninguém remove vira
lei.

`check_044_commit_visibility.py` deixou de reportar SKIP e passou a aprovar/reprovar — 550 checks
no harness, contra 547.

## 2.4 Drill da 021 — três defeitos, T045 fechada

`specs/021-observability-profile/tasks.md:150` (T045) nunca tinha sido executada. Rodando os
quatro cenários do quickstart, os três apareceram. Evidência completa em
`specs/021-observability-profile/drill-evidence-2026-08-23.md`.

### G12 — o log de acesso vazava dado pessoal (FR-009)

O único log por requisição era o do uvicorn, que **não passa pela cadeia de processadores do
`agenith.logging`**: sem correlation id, texto puro mesmo em produção (contra FR-001) e sem
`redact_log_event`. Imprimia a linha de requisição inteira, query string incluída:

```
INFO: 192.168.65.1:49672 - "GET /projects/…/invitations/lookup?email=t27email-…@example.com HTTP/1.1" 200 OK
```

`GET /projects/{id}/invitations/lookup?email=…` é justamente onde um endereço de e-mail vira
parâmetro de query — então endereços iam em claro para o stream de log, e para o Loki quando o
profile está ligado.

**Corrigido**: `CorrelationIdMiddleware` emite `http_request` (método, **path sem query**, status,
duração) via structlog, e o uvicorn sobe com `--no-access-log` nos dois Dockerfiles. Regressão em
`apps/api/tests/observability/test_access_log.py` (3 testes) mais um check vivo.

### G13 — o profile opcional não subia (drift de `:latest`)

Dois dos cinco containers morriam no start:

- `grafana/tempo` chegou na 3.0 e rejeita o bloco `compactor` do `tempo.yaml`
  (`field compactor not found in type app.Config`);
- `opentelemetry-collector-contrib` 0.159 removeu o exporter `loki`
  (`'exporters' unknown type: "loki"`).

Feature 021 estava marcada 44/45 e passava nos testes, porque nada nunca tinha subido o profile.

**Corrigido**: `tempo.yaml` sem `compactor`, `otel-collector-config.yml` com `otlphttp/loki`
apontando para `http://loki:3100/otlp` (caminho suportado desde o Loki 3.0), e **as sete imagens
pinadas** nas versões verificadas. A 022 já exige artefatos versionados — o profile era a exceção.

### G14 — o comando do quickstart derruba a stack de desenvolvimento

`docker compose -f docker-compose.yml -f docker-compose.observability.yml --profile observability up`
reconcilia **todos** os serviços dos arquivos informados. Rodado sobre uma stack de `make dev-up`,
recria api/web/postgres sem o overlay de dev e as portas publicadas somem. Descoberto do jeito
difícil: a primeira execução do drill derrubou a própria stack que estava validando. O cabeçalho
do `docker-compose.observability.yml` agora documenta a forma correta.

## 2.5 Drill da 022 — cenário 2 de backup/restore, quatro defeitos

`specs/022-hardening-backup-release/quickstart.md` cenário 2 nunca tinha sido executado contra um
alvo descartável. `./scripts/validate/drill_022_backup_restore.sh` agora faz o ciclo inteiro com
os scripts reais de `scripts/backup` e `scripts/restore` — **12 checks, todos passando**, incluindo
os controles negativos. Evidência em `specs/022-hardening-backup-release/drill-evidence-2026-08-23.md`.

### G15 — a CI testava contra um PostgreSQL major diferente do que se roda

`docker-compose.yml` usa `postgres:17-alpine`; o serviço da CI usava `postgres:16-alpine`. A suíte
inteira ficava verde contra uma major que ninguém executa. Descoberto porque o `pg_dump` 16 recusa
servidor 17: `aborting because of server version mismatch`. **CI alinhada para 17.**

### G16 — `restore_rustfs.sh` não conseguia restaurar num object store novo

```
fatal error: An error occurred (NoSuchBucket) when calling the ListObjectsV2 operation:
The specified bucket does not exist
```

O caso de desastre para o qual o script existe — "a fresh RustFS", nas palavras do próprio
docstring — é um store sem bucket nenhum. O `aws s3 sync` falhava antes de copiar o primeiro
objeto. A API cria o bucket no startup, mas o runbook restaura dados **antes** de subir a
aplicação e não deve depender dessa ordem. **Corrigido**: o script cria o bucket se faltar.

### G17 — `verify_restore.sh` aprovava um restore com zero objetos

A verificação cobria só o PostgreSQL. As linhas de `file_attachments` provam que o banco sabe dos
arquivos, não que os objetos voltaram — então um restore em que **todo anexo, avatar e artefato de
run sumiu** era reportado como `Verification PASSED`. Antes da correção do G16 era literalmente
esse o resultado: banco íntegro, bucket vazio, verificação verde.

**Corrigido**: novo `scripts/restore/verify_restore_objects.sh` compara chaves e tamanhos nos dois
buckets; `verify_restore.sh` passou a declarar que cobre só o banco; o runbook exige os dois e o
drill roda ambos com controle negativo.

### G18 — o runbook não listava as ferramentas exigidas

`pg_dump`/`pg_restore`/`psql` e a AWS CLI não vêm com a stack do Compose e não estavam
documentados. O runbook ganhou a seção com o comando containerizado usado no drill, incluindo o
alerta de que a versão do cliente PostgreSQL precisa bater com a do servidor.

## 2.6 Varredura de segurança — as imagens de produção bloqueavam o próprio gate

`security-scan.yml` roda o `container-scan` só quando recebe refs de imagem
(`if: inputs.image_ref_api != ''`), ou seja, **apenas num release**. Até alguém cortar um, ninguém
vê o resultado. Rodando pela primeira vez em 2026-08-23:

| Imagem | Antes | Depois |
|---|---|---|
| `apps/api` | **3 CRITICAL** + 52 HIGH | **0 CRITICAL + 9 HIGH**, todos sem correção upstream |
| `apps/web` | **2 CRITICAL** + 33 HIGH | **limpa** |

O gate funcionou como devia — ele **bloqueia**. O problema é que nunca tinha rodado, então o
projeto descobriria isso no dia do primeiro release.

### G19 — imagens de produção com CRITICAL sem waiver

- `apps/web`: `CVE-2026-31789` em `libssl3`/`libcrypto3`, com correção publicada (3.3.7-r0). A tag
  `nginx:1.27-alpine` só é reconstruída quando o nginx sai, então ela fica atrás das atualizações
  do próprio Alpine. **`RUN apk --no-cache upgrade`** no estágio final: 2 CRITICAL + 33 HIGH → **0/0**.
- `apps/api`: três CRITICAL em `perl-base` (`CVE-2026-13221`, `CVE-2026-42496`, `CVE-2026-8376`),
  **sem correção upstream**. Nada na imagem usa Perl — a aplicação é Python e nenhum caminho de
  runtime chama shell. O Debian marca o pacote como Essential, então a remoção precisa das flags
  de força. Feito, e **validado**: `alembic upgrade head` roda, o container sobe e
  `/health/ready` responde `{"database":"ok","redis":"ok","storage":"ok"}`.
- `apt-get upgrade` no estágio da API derrubou os HIGH de 52 para 16.
- Os dois HIGH restantes com correção (`setuptools`, `msgpack`) eram cópias **vendorizadas dentro
  do pip**, ferramenta de build que nada em runtime importa. `pip uninstall -y pip setuptools
  wheel` no fim do build: 16 → **9 HIGH**, todos sem correção upstream.

### G20 — a varredura de imagem só existia no dia do release

`./scripts/validate/drill_scan_images.sh` constrói as duas imagens de produção, roda o trivy e
passa o resultado pelo `scripts/ci/check_scan_findings.py` com os waivers reais — o mesmo gate da
CI, em um comando. Entrou no `make drills`. Ele separa explicitamente o que **tem correção**
(não deveria estar numa imagem publicada) do que não tem.

**Sugestão não implementada**: dar um gatilho `schedule` semanal ao `security-scan.yml`, para que
CVE nova em imagem publicada apareça sem depender de alguém cortar release. Envolve custo de CI
recorrente — decisão sua.

### Nota sobre dependências

`pip-audit` limpo. `npm audit` limpo no web. No mobile, `npm audit fix` (não-force) removeu um HIGH
(`image-size`, DoS por loop infinito). Sobram 4 HIGH e 10 moderate, **todos dentro de
expo/metro** — cadeia de build, não código embarcado — e todos exigindo `--force`, ou seja, salto
de major do Expo. Não fiz: é decisão de produto, não de higiene. O gate da CI bloqueia só em
`critical`, então nada disso a derruba hoje.

## 2.7 Os portões que ninguém rodava

### G21 — `make lint` estava quebrado

O alvo chamava `ruff` e `mypy` sem caminho, e eles vivem em `apps/api/.venv`, não no PATH. Em
qualquer checkout que não tivesse ativado o venv — ou seja, todo checkout novo — dava
`/bin/sh: 1: ruff: not found` e o make abortava com erro 127. O Makefile passa a resolver o
interpretador do venv quando ele existe e a cair para o `python3` do PATH quando não (é o caso da
CI, que instala no ambiente do runner). O alvo também ganhou `mypy` e os dois `tsc`, que estavam
fora dele mesmo sendo portões da CI.

Verificado depois: `make lint`, `make config`, `make validate`, `make test` e `make e2e` todos
saem 0.

### G22 — os testes do próprio gate de release nunca rodavam

`scripts/ci/` guarda o código que decide se um release é bloqueado: o normalizador de findings, a
lógica de waiver e as asserções estruturais sobre o `release.yml`. Ele tem 15 testes, e **nenhum
workflow os executava** — a CI roda `pytest` a partir de `apps/api` e nunca chega nesse diretório.
O portão que guarda todo release não tinha portão nenhum.

Rodados agora: 15 passando. Job `release-gate-tests` novo no `ci.yml`.

## 3. Tarefas abertas rastreadas pelas specs

| Item | Onde | Situação real |
|---|---|---|
| T035 quickstart completo em device | `specs/018-mobile-foundation/tasks.md:154` | nunca executado em device/simulador; `validation-matrix.md` registra só AUTOMATED PASS |
| T041 quickstart completo em device | `specs/019-mobile-project-work/tasks.md:161` | idem |
| T048 quickstart completo em device | `specs/020-mobile-push/tasks.md:150` | idem, com adapter mockado |
| ~~T045 quickstart com profile on/off~~ | `specs/021-observability-profile/tasks.md:150` | **FECHADA 2026-08-23** — 18 checks vivos + 15 no drill; três defeitos achados e corrigidos (§2.4) |
| T028 tag `vX.Y.Z` → ghcr.io | `specs/022-hardening-backup-release/tasks.md:127` | **bloqueado**: exige humano empurrar a tag |
| T038 quickstart em ambiente descartável | `specs/022-hardening-backup-release/tasks.md:151` | cenários 1 e **2 executados** (§2.5); o 3 exige empurrar tag e publicar no ghcr.io |
| T027 drills da 022 | `specs/024-product-convergence/tasks.md:99` | depende de T028/T038 acima |

Nada aqui é regressão de código; são evidências de execução externa que faltam.

## 4. Lacunas reais que nenhuma spec cobre

### G1 — Entrada de comando/busca não existe (PRD §24)

`docs/product/PRD.md:355` lista `command/search entry` como **obrigatório** em UX, e
`docs/product/ROADMAP.md` Wave 2 lista "search inicial". Nenhum dos 154 endpoints do OpenAPI é de
busca e não há paleta de comando em `apps/web/src/features/`. É o único requisito explícito do PRD
sem implementação e sem spec.

### G2 — `scripts/validate/` não cobria 001 e 018–027 — **FECHADA (parcial) em 2026-08-23**

Adicionados `check_001_foundation.py` (14 checks), `check_025_user_lifecycle.py` (25),
`check_026_parity.py` (27) e `check_027_invitations_tenancy.py` (22) — 88 checks novos, todos
passando na primeira execução contra a stack viva. Destaques:

- 001 cenário 2 é o drill destrutivo de verdade: para o Redis, exige `503` em `/health/ready`
  com `checks.redis == "error"`, exige `200` em `/health/live`, religa e espera voltar.
- 025 FR-007 (auto-reativação não desfaz desativação administrativa) era descrito no quickstart
  como verificável só por consulta direta ao banco; aqui vira comportamento observável — a conta
  continua sem conseguir logar.
- 026 cenário 7 é a correção que motivou a feature: quem não iniciou não cancela (403).

Continuam sem checagem viva **018–020** (dependem de device/simulador) e **021** (depende do
profile de observabilidade); **022–024** são drills de release/host externo.

### G3 — Os checks vivos nunca rodavam em CI — **FECHADA em 2026-08-23**

Novo job `integration` em `.github/workflows/ci.yml`: escreve `.env` a partir de `.env.example`
com uma chave Fernet gerada na hora, sobe `docker-compose.yml` + `docker-compose.dev.yml`, espera
`/health/ready` e roda `scripts/validate/run.py`. `COMPOSE_FILE` é definido no nível do job porque
`run.py` também chama `docker compose exec -T redis` para limpar o rate limiter. Em falha, despeja
os logs dos containers.

### G4 — Não havia teste E2E de navegador — **FECHADA em 2026-08-23**

`apps/web/e2e/` com Playwright, 3 jornadas contra a stack viva, rodando no job `integration` logo
depois do harness. `make e2e` roda local.

- `auth-shell.spec.ts` — cadastro pela UI de verdade (registro → token lido do Mailpit → verificação
  → login), sessão sobrevivendo a reload, e troca de locale/tema persistindo entre reloads.
- `project-journey.spec.ts` — a regressão que motivou a suíte: 024 T011 descobriu que uma navegação
  de documento para `/boards/:id` e `/tasks/:id` era servida como JSON da API em vez do SPA, porque
  o caminho é rota de cliente **e** recurso de API. Foi corrigido e verificado à mão. A suíte de
  componente nunca poderia ver: precisa de servidor real e reload real.

**A suíte achou um defeito na primeira execução.** `usePreferences` era um hook que fazia a própria
hidratação — e tinha **dois consumidores**, `LanguageSwitcher` e `ThemeSwitcher`. Cada um disparava
seu `GET /users/me/preferences` e cada um escrevia de volta no mesmo estado compartilhado de
locale/tema. Trocar o idioma corria contra a resposta em voo *do outro componente*, que respondia
com o valor armazenado e revertia a escolha em silêncio. Extraído para um `PreferencesProvider`
único: uma requisição, um dono, um escritor — e uma escolha feita durante a hidratação vence a
resposta e ainda é persistida (`persist*` não podia mandar pro servidor porque `isAuthenticatedRef`
ainda era `false`). Regressão fixada em `tests/i18n/locale-hydration-race.test.tsx`, que foi
verificada falhando sem a correção.

### G5 — `mypy .` falhava; os testes não eram checados — **FECHADA em 2026-08-23**

`explicit_package_bases = true` em `[tool.mypy]` resolve o módulo duplicado. Os 10 erros que
apareceram foram corrigidos de verdade, não silenciados:

- `tests/ideas/test_lifecycle_state_machine.py` — `pytest.mark.parametrize` aceita
  `Iterable[object]` e esse tipo esperado se propagava de volta para o `sorted`, resolvendo o
  parâmetro do `lambda` como `object`. Chaves nomeadas + constantes anotadas.
- dois fixtures que dão `yield` declaravam o tipo do valor, não `Iterator[...]`.
- `tests/identity/test_rate_limit_integration.py` — `last_response = None` antes do laço tornava
  o tipo `Any | None`.
- `tests/tasks/test_task_plan_generate.py` — `payload` recebe duas formas distintas.
- `src/agenith/approvals/api/router.py:75` — o `type: ignore` fixava só `attr-defined`; sob a
  outra resolução o erro é `union-attr`.
- `pyyaml`/`types-PyYAML` passam a ser dependências declaradas de dev: um teste importava `yaml`
  pegando carona no transitivo do `uvicorn[standard]`.

A CI passou a rodar `mypy .` (670 arquivos, limpo) no lugar de `mypy src` (364).

### G6 — Nenhuma medição de cobertura — **FECHADA em 2026-08-23**

Medido e transformado em piso nos três apps. `make coverage` roda os três; a CI passou a
enforçar em cada job.

| App | Medido 2026-08-23 | Piso |
|---|---|---|
| `apps/api` (branch coverage) | **91,51%** — 12.026 statements, 1.686 branches, 929 testes | `fail_under = 89` |
| `apps/web` | 81,3% stmts · 82,0% branches · 69,6% funcs | 78 / 78 / 66 |
| `apps/mobile` | 83,2% stmts · 74,2% branches · 86,4% funcs · 85,1% linhas | 80 / 71 / 83 / 82 |

Dois detalhes que mudam o número: o Jest media só os arquivos que algum teste importava (90,1%
de statements); com `collectCoverageFrom` sobre `src/` e `app/` inteiros, cai para os 83,2% reais.
E a cobertura do backend é `branch = true` — statement-only dava 94%.

Cobertura é opt-in local (`pytest --cov`) para o ciclo diário não sair de ~3min para ~4min; a CI
sempre mede.

### G7 — Acessibilidade sem verificação automática — **FECHADA em 2026-08-23**

`apps/web/tests/a11y/axe.test.tsx`: varredura `axe-core` com as tags `wcag2a/2aa/21a/21aa/22aa`
sobre o AppShell e as superfícies compartilhadas (listagem com dados, vazia, em erro, e diálogo
aberto). Seis testes, zero violação.

Duas decisões:

- a regra `color-contrast` fica desligada — jsdom não tem layout nem canvas, então ela só emitia
  ruído; contraste é asserido nos valores reais de token em `tests/theme/tokens.test.ts`;
- há um **controle negativo** (`actually reports a violation when one is present`): sem ele, uma
  suíte verde também seria o resultado esperado de o axe não estar rodando.

### G8 — `specs/028-brainstorm-workspace/tasks.md` fora do padrão — **FECHADA em 2026-08-23**

Convertida para `- [x] TNNN <título>` com os detalhes recuados. Passa a contar 20/21; T021
(validação visual do arrasto/agrupamento no navegador) fica aberta com a nota de que os caminhos
de API dos 12 cenários já rodam em `check_028_brainstorm_lanes.py`.

### G9 — Realtime declarado na arquitetura, ausente no produto

`docs/architecture/ARCHITECTURE.md:93` prevê WebSocket/SSE para board, notificações e progresso de
run. Nenhum endpoint WS existe. É decisão consciente ("progressiva"), mas nenhuma spec a rastreia.

### G10 — 10 avisos de `react-hooks/exhaustive-deps` — **FECHADA em 2026-08-23**

Zero avisos em web e mobile. As sete funções `refresh`/`reload` recriadas a cada render viraram
`useCallback` com as dependências reais e entraram nos deps dos efeitos.

Dois casos não eram mecânicos:

- `WorkspacesPage` — o efeito de montagem semeava o padrão lendo `organizationId`. Trocado por
  atualização funcional (`setOrganizationId((selected) => selected || items[0]?.id || '')`) para
  não depender do estado que ele mesmo define. Usar `??` aqui **quebrou** a tela: o estado inicial
  é `''`, falsy mas não nullish, então o padrão nunca era semeado — e o `tsc` não pegou, porque
  `selected` é `string` e o `??` some no tipo. O teste `TenancyManagement` pegou.
- mobile `[ideaId]`/`[taskId]` — o efeito sincroniza o rascunho editável com o dado carregado.
  Incluir a dependência crua reescreveria uma edição em andamento a cada refetch; a versão nova
  guarda com `!editing`, então fechar o editor ressincroniza e digitar não é atropelado.

## 5. Specs propostas

| # | Feature | Fecha | Prioridade |
|---|---|---|---|
| 039 | `command-palette-search` — busca cross-entidade com escopo de tenancy + `Ctrl/Cmd+K` | G1 | **P1** — único requisito do PRD sem implementação |
| ~~040~~ | ~~`validation-ci-gate`~~ — **feito em 2026-08-23**, sem precisar de spec: é trabalho de portão, não de produto | G2, G3 | — |
| ~~041~~ | ~~`e2e-browser-suite`~~ — **feito em 2026-08-23**, sem spec: é infraestrutura de teste | G4 | — |
| ~~042~~ | ~~`quality-gate-hardening`~~ — **feito em 2026-08-23** (mypy sobre `tests/`, pisos de cobertura nos três apps, `axe-core`, zero avisos de hook) | G5–G7, G10 | — |
| ~~044~~ | ~~`commit-before-response`~~ — **implementada em 2026-08-24**, ADR-0016 | G11 | — |
| 043 | `realtime-progressive` — SSE/WS para board, notificações e progresso de run | G9 | **P3** |

Correções pontuais (não precisam de spec): normalizar `specs/028-.../tasks.md` para checkbox (G8).
