# Resumo de sessão — retomar

**Última atualização**: 2026-08-23

## Onde parou

Branch `main`, working tree com mudanças **não commitadas**. Nada foi commitado — aguardando
autorização explícita.

Esta sessão não implementou features novas: auditou o projeto contra as specs, subiu o ambiente
de verdade pela primeira vez, e a partir daí corrigiu o que a execução real revelou. Também
unificou o padrão das telas de listagem e reorganizou Configurações.

## Estado verificado (executado, não inferido)

| Suíte | Resultado |
|---|---|
| `apps/api` pytest (contra Postgres do Compose) | 808 passando |
| `apps/api` ruff + mypy | limpo |
| `apps/web` vitest / tsc / eslint | 243 passando / limpo / 0 erros |
| `apps/mobile` jest / tsc / eslint | 62 passando / limpo / 0 erros |
| `scripts/validate/run.py` (quickstarts 002–004 contra stack viva) | 81 checks passando |
| detector de anti-padrão de UI | 0 achados (eram 6) |

As 431 falhas de pytest que apareciam localmente eram **ausência de Postgres**, não regressão.
`./scripts/test-backend.sh` sobe um banco `agenith_test` dedicado e roda a suíte inteira.

## Defeitos reais encontrados rodando os quickstarts

1. **Convite nunca podia ser aceito.** `accept_invitation` exigia `OrganizationMembership`
   prévio, e nada no sistema criava uma exceto fundar a Organização — toda Organização era
   permanentemente de uma pessoa só. Aceitar agora provisiona o caminho completo
   (Organization MEMBER → Workspace VIEWER → Project com o papel aprovado). FR-013 reescrita.
2. **Trilha de auditoria gravada e ilegível.** Eventos do ciclo de convites gravavam só
   `project_id`, mas a listagem filtra por `organization_id`. `record_audit_event` agora resolve
   o caminho de tenancy completo na escrita.
3. **Rate limit derrubava login legítimo.** O contador de login incrementava em toda tentativa e
   nunca zerava no sucesso: 5 logins bem-sucedidos em 15 min travavam a conta. Só falhas contam.
4. **`GET /projects/{id}` não existia**, apesar de referenciado por T029/T032 e pelo quickstart;
   mobile filtrava a lista no cliente como workaround.
5. **`GET /organizations` não devolvia `role`**, que o contrato especifica e o gate de owner
   precisa.
6. **Listagem de auditoria exigia `organization_id`** — o contrato define como opcional.
7. **`.env.prod.example` não declarava `AGENITH_API_IMAGE`/`WEB_IMAGE`/`VERSION`**: seguir a doc
   para subir produção falhava no `docker compose config`.
8. **Botão Salvar morto** nos diálogos de edição de Projeto e Workspace — `type="submit"` fora
   do `<form>`. `Dialog` agora aceita `onSubmit` e é o próprio form.
9. **`--color-warning` reprovava em contraste** (3.62:1 sobre branco, mínimo AA é 4.5:1).

## Lacunas de portão fechadas

- `vitest` nunca rodava no CI; `apps/mobile` não tinha job nenhum; não havia lint no front-end.
- `npm test` estava em watch mode (travaria o CI).
- `make config` apontava para `compose.yml`, renomeado há tempos.
- `ruff` do CI ignorava `migrations/` (17 violações).

## Front-end

`Button` reconstruído em classes (estilo inline não permite `:hover`/`:active`/`:disabled`),
`DataTable`/`ListPage`/`Tabs` novos, e todas as listagens passaram a seguir o padrão da tela de
Projetos. Configurações virou configuração de fato: credenciais de IA, catálogo de modelos e
preços saíram de `/ai-admin` para Settings › Organização; override de modelo para Settings ›
Workspace; conexão GitHub para `/integrations`. `/ai-admin` virou `/ai-usage`, só relatório.
Detalhes em `specs/023-frontend-workspace-review/tasks.md`, fase 7.

## Sessão de 2026-08-23 — auditoria e fechamento de portões

Auditoria completa spec × implementação registrada em `docs/GAP-ANALYSIS.md`. Estado executado:
backend 929, web 314, mobile 62, `scripts/validate/run.py` **529 passed / 0 failed** em 31
features, `mypy .` limpo em 670 arquivos, ruff limpo.

Fechado nesta sessão:

- **Flakiness de suíte** — `testTimeout` de 20s em `apps/mobile/jest.config.js` e
  `apps/web/vitest.config.ts`; o padrão de 5s derrubava 5 suítes do mobile sob carga de CPU.
- **Harness estendido** — `check_001_foundation.py` (14), `check_025_user_lifecycle.py` (25),
  `check_026_parity.py` (27), `check_027_invitations_tenancy.py` (22). 88 checks novos.
- **CI roda o harness** — novo job `integration` sobe o Compose e executa `run.py`.
- **`mypy` cobre os testes** — `explicit_package_bases`; 10 erros reais corrigidos; CI passou de
  `mypy src` (364 arquivos) para `mypy .` (670).
- **`specs/028/tasks.md`** normalizada para checkbox (20/21).
- **Cobertura medida e com piso** nos três apps — API 91,51% (branch), web 81,3%, mobile 83,2%;
  `make coverage` roda os três e a CI enforça em cada job.
- **`axe-core`** em `apps/web/tests/a11y/axe.test.tsx` — 6 testes, zero violação WCAG 2.2 AA,
  com controle negativo pra provar que a varredura roda de fato.
- **Zero avisos de `react-hooks/exhaustive-deps`** em web e mobile.
- **Suíte E2E de navegador** (`apps/web/e2e/`, Playwright, 3 jornadas) rodando no job
  `integration` logo depois do harness; `make e2e` roda local.
- **Defeito real achado pelo E2E**: `usePreferences` hidratava por consumidor — `LanguageSwitcher`
  e `ThemeSwitcher` disparavam cada um seu `GET /users/me/preferences` e escreviam no mesmo estado,
  então trocar o idioma corria contra a resposta em voo do outro e era revertido em silêncio.
  Extraído para `PreferencesProvider` (um dono, uma requisição); regressão em
  `tests/i18n/locale-hydration-race.test.tsx`, verificada falhando sem a correção.
- **Dois defeitos de infraestrutura de teste**: rodar cobertura local derrubava o container `web`
  (o repórter `lcov` escreve 3MB de HTML dentro do bind mount e o watcher do Vite morria com
  `EINVAL scandir`); e a busca do Mailpit por `to:` é full-text, então com a caixa cheia o harness
  pegava o token de outra conta.

## Sessão de 2026-08-23 (continuação) — drill da 021

`T045` da 021 nunca tinha rodado. Rodando os quatro cenários do quickstart apareceram três
defeitos reais, todos corrigidos (detalhe em `docs/GAP-ANALYSIS.md` §2.4 e em
`specs/021-observability-profile/drill-evidence-2026-08-23.md`):

- **G12** — o log de acesso do uvicorn não passa pela cadeia do `agenith.logging`, então imprimia
  a query string em claro: `…/invitations/lookup?email=…` colocava e-mail no stream de log.
  `CorrelationIdMiddleware` passou a emitir `http_request` (path sem query) e o uvicorn sobe com
  `--no-access-log`.
- **G13** — o profile opcional não subia: Tempo 3.0 rejeita `compactor` e o OTel Collector 0.159
  removeu o exporter `loki`. Configs corrigidas e **as sete imagens pinadas**.
- **G14** — o comando do quickstart, rodado sobre uma stack de dev, recria api/web/postgres sem o
  overlay e as portas publicadas somem.

021 fechou 45/45.

## Sessão de 2026-08-23 (continuação 2) — drill de backup/restore da 022

Cenário 2 do `quickstart.md` da 022 nunca tinha rodado contra alvo descartável.
`./scripts/validate/drill_022_backup_restore.sh` faz o ciclo inteiro com os scripts reais —
**12 checks**, incluindo controles negativos. Quatro defeitos, todos corrigidos (§2.5 do
GAP-ANALYSIS; `specs/022-.../drill-evidence-2026-08-23.md`):

- **G15** — a CI rodava `postgres:16-alpine` e o Compose `postgres:17-alpine`. Suíte verde contra
  uma major que ninguém executa. CI alinhada.
- **G16** — `restore_rustfs.sh` falhava com `NoSuchBucket` num object store novo, que é
  exatamente o caso de desastre para o qual ele existe. Passou a criar o bucket.
- **G17** — `verify_restore.sh` aprovava um restore com **zero objetos**: cobria só o banco, e as
  linhas de `file_attachments` sobrevivem. Novo `verify_restore_objects.sh`.
- **G18** — o runbook não listava `pg_dump`/`psql`/AWS CLI como pré-requisitos.

`make drills` novo roda os drills da 021 e da 022.

## Sessão de 2026-08-23 (continuação 3) — varredura de segurança

O `container-scan` do `security-scan.yml` só roda num release, então nunca tinha rodado. Rodei:

| Imagem | Antes | Depois |
|---|---|---|
| `apps/api` | **3 CRITICAL** + 52 HIGH | **0 CRITICAL + 9 HIGH**, todos sem correção upstream |
| `apps/web` | **2 CRITICAL** + 33 HIGH | **limpa** |

O gate estava certo — ele bloqueia. Só nunca tinha sido executado, então o projeto descobriria no
dia do primeiro release. Correções: `apk upgrade` no estágio final do web; `apt-get upgrade`,
remoção do `perl-base` (três CRITICAL sem correção upstream, e nada na imagem usa Perl) e
`pip uninstall pip setuptools wheel` (cópias vendorizadas, ferramenta de build) na API. Validado
com `alembic upgrade head` + `/health/ready` na imagem endurecida.

`./scripts/validate/drill_scan_images.sh` novo, no `make drills`. Detalhe em §2.6 do GAP-ANALYSIS.

## Sessão de 2026-08-23 (continuação 4) — os portões que ninguém rodava

- **G21** — `make lint` estava quebrado: chamava `ruff`/`mypy` sem caminho e eles vivem em
  `apps/api/.venv`. Em todo checkout novo dava `ruff: not found` e erro 127. Makefile passa a
  resolver o venv quando existe, com fallback para o PATH (caso da CI). O alvo ganhou também
  `mypy` e os dois `tsc`.
- **G22** — `scripts/ci/` (o código que decide se um release é bloqueado) tem 15 testes que
  **nenhum workflow executava**: a CI roda `pytest` de `apps/api` e nunca chega lá. 15 passando;
  job `release-gate-tests` novo.

`make lint`, `make config`, `make validate`, `make test` e `make e2e` verificados saindo 0.

## Próximos passos

1. Revisar o diff e decidir o commit.
2. **G11 (§2.3 do GAP-ANALYSIS) é o item mais urgente, e o mecanismo está provado**: `get_db`
   commita no teardown da dependência `yield`, que roda depois de a resposta ser entregue —
   25 de 25 amostras com a linha visível +0,7 a +3,3 ms **depois** do 200. Vale para todos os
   ~150 endpoints mutantes. Brief pronto em `specs/backlog/044-commit-before-response.md`;
   falta rodar `/speckit.specify`. Não implementei porque fronteira de transação é arquitetura
   e o `CLAUDE.md` exige spec/ADR.
   - Instrumento preciso: `apps/api/.venv/bin/python scripts/validate/g11_commit_timing_probe.py`
   - Instrumento no portão: `check_044_commit_visibility.py`, reporta SKIP com o número medido
3. Resto do `docs/GAP-ANALYSIS.md` §5: só itens de produto (busca/paleta e realtime) e os drills
   que dependem de push humano — nenhuma lacuna de portão em aberto.
4. Busca/paleta de comando (G1, PRD §24) e realtime (G9) precisam de `/speckit.specify` antes de
   qualquer código.
5. Drills da 022 (T028 tag→ghcr.io, T038) e fechamento da 024 T027 — dependem de push humano.
