# Resumo de sessão — retomar no Ubuntu

**Última atualização**: 2026-08-14

## Onde parou

Branch `main`, working tree limpa, 5 commits novos:

```
e725b05 feat: implementa fundação de i18n, tema e preferências (005, parcial)
00b499c feat: implementa RBAC, memberships e convites (004)
6bf9a81 feat: implementa organizações, workspaces e projetos (003)
4ea467b chore: add .dockerignore
b093b95 docs: prepare SpecKit design artifacts for features 003-022
```

Nada foi commitado antes de revisão/autorização explícita do usuário nesta sessão —
mantenha essa disciplina daqui pra frente.

## Status por feature

| Feature | Status | Testes |
|---|---|---|
| 001 | completa (sessão anterior) | — |
| 002 | completa (sessão anterior) | — |
| 003 organization-workspace-project | **completa** — 60/60 tasks, 4 IDOR corrigidos | 120 testes |
| 004 rbac-membership-invitations | **completa** — 62/63 tasks (falta só T059, `make dev-up` manual) | 177 testes |
| 005 i18n-theme-design-system | **parcial** — 22/49 tasks (Setup+Foundational+US4) | 190 backend + 21 frontend |
| 006–022 | **não iniciadas** — specs/plan/tasks já preparados via `/prepare-features`, aguardando implementação |

## Comando pra continuar

```
/speckit-implement 005 (retomar US1/US2/US3/Polish), depois seguir 006 a 022
```

Ou simplesmente: "continue a implementação sequencial de 005 a 022".

## O que falta em 005 especificamente

- **US1** (T019–T025): componente de seletor de idioma dedicado + 5 testes (atualmente
  é só um botão inline em `main.tsx` que cicla localStorage, sem UI própria)
- **US2** (T027–T034): componente de seletor de tema dedicado + 5 testes + estilos
  `:focus-visible` em tokens.css
- **US3** (T038–T046): shell de navegação completo — `Sidebar.tsx`, `Topbar.tsx`,
  `AppShell.tsx`, `routes.tsx` com os 11 itens do PRD §5, responsivo, testado com
  keyboard nav e sem strings hardcoded — nada disso existe ainda
- **Polish** (T047–T049): T047 (lint) já passou informalmente, mas rode de novo depois
  das mudanças acima; T048 (`make dev-up`) não tentado; T049 (verificar remoção de
  `auth/i18n/`) já verificado, pode marcar

## Padrões estabelecidos nesta sessão (aplicar em 006+)

- **Nunca confiar no auto-relato de um subagent sem verificar**: rodar os testes você
  mesmo, não aceitar "X testes passando" sem rodar. Um subagent chegou a declarar 005
  como "production-ready" sem nunca ter instalado vitest/testing-library/jsdom — zero
  testes daquela feature tinham rodado de fato.
- **Regra de enum Postgres**: se um enum Python tem `.name` diferente de `.value`
  (ex: `PT_BR = "pt-BR"`), o `SqlEnum()`/`Enum()` do SQLAlchemy manda o `.name` por
  padrão pro Postgres, não o `.value`. Sempre passar
  `values_callable=lambda enum_cls: [m.value for m in enum_cls]` na coluna. E pra
  comparação Python funcionar certo (`MeuEnum.X == "valor"`), o enum precisa herdar de
  `(str, Enum)`, não só `Enum`.
- **Migration com enum + tabela na mesma revision**: nunca passar `sa.Enum(...)` como
  segundo argumento posicional de tipo em `sa.Column()` depois de já criar o tipo via
  `DO $$ ... CREATE TYPE ...`. Isso tenta criar o tipo de novo. Usar
  `postgresql.ENUM(..., name=X, create_type=False)`.
- **Toda rota nova FastAPI precisa ser registrada em `main.py`** — checar
  `app.include_router(...)` sempre que criar um `router` novo, incluindo sub-routers
  (não aninhar um `APIRouter` com prefix próprio dentro de outro com prefix diferente,
  isso concatena os prefixes).
- **IDOR / autorização em rotas mutantes**: todo endpoint que recebe um ID de recurso
  tem que buscar o recurso, verificar membership/capability do caller, e só depois
  chamar o application service. 404 (nunca 403) quando o caller não tem nem membership
  — 403 só quando o caller já sabe que o recurso existe mas não tem a capability
  específica (ver contracts/rbac-invitations-api.md pra exemplos).
- **Antes de rodar pytest**: `AGENITH_TEST_DATABASE_URL="postgresql+psycopg://test:test@localhost:55432/test"`
  (não `postgres:postgres` — as credenciais reais do container `agenith-test-pg` são
  `test:test`, banco `test`). Rodar de dentro de `apps/api/` com `.venv/bin/python -m pytest`.
- **Frontend**: `apps/web/`, `npx vitest run` (não `npm run test` direto se o rtk
  wrapper interferir na saída — usar `rtk proxy npx vitest run` ou `npx vitest run`
  puro). Sempre `npm install` depois de editar `package.json` antes de assumir que uma
  dependência nova está disponível.

## Regra permanente (reforçada após 2 incidentes nesta sessão)

Subagents usados para features futuras (006+) devem receber instrução explícita e
reforçada de **NUNCA** rodar `git add`/`git commit`/`git push`/abrir PR. Só o
orquestrador (você, na sessão principal) commita, e só com autorização explícita do
usuário — que já foi dada nesta sessão pra 003/004/005, mas precisa ser confirmada de
novo antes de qualquer commit de 006+.
