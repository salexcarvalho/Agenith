# ADR-0015 — Papel GUEST com escopo restrito ao brainstorm

**Status:** Aceito (feature 037) · **Relacionado:** 004 (RBAC), 009/028 (brainstorm), 027 (convites)

## Contexto

A visão do produto pede "board de ideias com convidados": pessoas externas contribuindo ideias
sem virarem membros plenos do projeto. O RBAC (004) é fail-closed por matriz de capacidades;
convites (027) já passam por proposta+aprovação humana.

## Decisão

1. **Novo papel de projeto `GUEST`**, concedido pelo fluxo de convite existente (027) — mesma
   proposta, mesma aprovação humana, mesma auditoria. Nenhum fluxo paralelo.
2. **Escopo mínimo (fail-closed)**: GUEST recebe somente `brainstorm:view`,
   `brainstorm:card:create`, `brainstorm:card:edit` e `idea:comment`. Todo o resto — boards,
   tasks, arquivos, agentes/IA, aprovações, memória, SpecKit, GitHub, settings — permanece
   negado pela matriz (nenhuma entrada = negado).
3. **Sem acesso à memória do projeto nem a execuções de agente** (nem leitura): convidados não
   veem `agent:run:view` — o contexto de IA do projeto é interno.
4. A UI oferece GUEST nos seletores de papel de convite/atribuição existentes.

## Consequências

- Convidado entra, vê o board de brainstorm e contribui cartões/comentários; não enumera nada
  além (404 nas superfícies protegidas por capacidade).
- Elevação de acesso é uma reatribuição de papel normal (auditada, aprovada).
- Restringir ainda mais (ex.: só cartões próprios editáveis) fica para iteração futura se a
  prática mostrar necessidade.

> Ponto de decisão de produto — revisão humana recomendada: o conjunto exato de capacidades
> do GUEST (§2-§3) segue o princípio fail-closed; ampliar exige nova decisão.
