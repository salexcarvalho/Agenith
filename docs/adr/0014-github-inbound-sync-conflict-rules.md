# ADR-0014 — Regras de conflito da sincronização inbound do GitHub

**Status:** Aceito (feature 033) · **Estende:** ADR-0007

## Contexto

O ADR-0007 fixa a Task do Agenith como fonte da verdade inicial: issues são criadas/vinculadas
a partir do Agenith e não sobrescrevem Tasks automaticamente. A feature 033 introduz o caminho
inverso — webhooks do GitHub (issues, PRs, commits, checks) chegando ao Agenith — e por isso
precisa de regras explícitas de conflito antes de qualquer implementação.

## Decisão

1. **Reflexo, não escrita.** Eventos inbound atualizam somente o *estado espelhado do vínculo
   externo* (`task_github_refs` e tabelas associadas: estado da issue, PRs vinculados, commits,
   status de checks) e o histórico de atividade. Nenhum campo de domínio da Task
   (título, descrição, coluna, prioridade, assignees) é alterado por evento inbound.
2. **Divergência é visível, nunca resolvida em silêncio.** Se o estado espelhado contradiz o
   estado da Task (ex.: issue fechada no GitHub, Task fora da coluna final), o vínculo é marcado
   como `diverged` e exibido na UI. A resolução é sempre uma ação humana existente
   (mover a Task ou reabrir a issue a partir do Agenith).
3. **Movimento automático é opt-in e passa pelo 013.** Um ajuste por projeto
   (`auto_move_on_issue_close`, padrão **desligado**) pode mapear "issue fechada" → mover a Task
   para uma coluna configurada. Quando ligado, o movimento é um `INTERNAL_WRITE` do motor de
   aprovações (013): política AUTO move e registra; HUMAN_REQUIRED cria approval request e nada
   se move até a aprovação. O evento inbound jamais contorna a política.
4. **Idempotência e auditabilidade.** Webhooks validam assinatura (`X-Hub-Signature-256`),
   deduplicam por `X-GitHub-Delivery` e são reprocessáveis sem efeito duplicado. Todo efeito de
   evento inbound é auditável (evento, delivery id, vínculo afetado, resultado).
5. **Agenith continua autoritativo.** Em qualquer conflito de conteúdo, o valor do Agenith
   prevalece; o dado do GitHub permanece disponível como estado espelhado.

## Consequências

- O Kanban pode exibir estado real de issue/PR/checks sem risco de corrida com edições humanas.
- O único caminho em que um evento externo altera domínio (mover Task) é explícito, por projeto,
  e governado pela mesma política de aprovação de qualquer escrita interna.
- Colunas → estados do GitHub não são sincronizados no sentido Agenith→GitHub nesta fase
  (fechar issue ao mover Task fica fora de escopo; continua sendo ação humana explícita).

> Ponto de decisão de produto — revisão humana recomendada: o padrão desligado do
> `auto_move_on_issue_close` e o escopo "reflexo apenas" seguem Constituição II/III.
