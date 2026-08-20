# ADR 0013 — Geração de tarefas por IA após aprovação de especificação

**Status:** aceito · 2026-08-20 · **Ponto de decisão de produto — revisão humana recomendada**

## Contexto

O PRD §12 diz: "AI may suggest task titles, descriptions… The human decides whether to
create/update the task" e o §10 acrescenta "AI may not silently create a task set from
the idea". A visão de produto (Raio-X, seção §5) pede geração automática de tarefas
depois que uma especificação é aprovada — com rastreabilidade
Idea → Especificação → Task.

As duas posições não são contraditórias se "silently" for o operativo: o que o PRD
proíbe é criação de tarefas sem decisão humana. A 030 introduziu exatamente essa
decisão: a aprovação humana de uma Especificação, gateada pela 013.

## Decisão

1. A IA pode **propor** um conjunto de tarefas derivado de uma Especificação corrente
   (aprovada). A proposta é inerte — o mesmo padrão da análise de board (029).
2. A **materialização** das tarefas é uma ação humana explícita ("aplicar plano de
   tarefas"), executada como INTERNAL_WRITE atrás do policy check da 013 — pelo default
   fail-closed, exige aprovador elegível até que a política do projeto diga o contrário.
3. Cada Task criada registra o usuário aplicador como reporter e carrega os vínculos
   `task→spec` e (via spec) `task→idea`, fechando a cadeia de rastreabilidade.
4. O PRD §12 permanece válido na leitura acima; este ADR registra a interpretação em vez
   de alterar o PRD. Se a revisão humana discordar, a feature 031 é o único consumidor e
   pode ser ajustada sem efeito cascata.

## Consequências

- O fluxo da visão (spec aprovada → tarefas) existe sem enfraquecer Constitution II/III.
- Duas aprovações humanas distintas no caminho (spec e apply de tarefas) — deliberado:
  aprovam coisas diferentes (o plano vs. a criação em lote no board).
- 032 (issues em lote no GitHub) consumirá as tasks geradas com o mesmo desenho.
