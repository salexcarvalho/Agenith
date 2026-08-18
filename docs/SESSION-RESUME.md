# Resumo de sessão — retomar

**Última atualização**: 2026-08-18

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

## Próximos passos

1. Revisar o diff e decidir o commit (inclui trabalho pendente da 028, brainstorm lanes).
2. Estender `scripts/validate/` para as features 005–021 — o padrão está montado, cada uma é um
   `check_0NN_*.py` novo registrado em `run.py`.
3. Drills da 022 (T016 install limpo, T028 tag→ghcr.io, T030 rollback) e fechamento da 024.
