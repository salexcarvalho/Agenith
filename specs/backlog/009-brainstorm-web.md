# 009 — Brainstorm Web

**Planned SpecKit name:** `009-brainstorm-web`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Build the simplified web spatial canvas for ideas, relations and collaborative project brainstorming.

## Dependencies

- `006-ideas`
- `008-files-storage`
- `005-i18n-theme-design-system`

## In scope

- Canvas with pan/zoom
- Idea cards with X/Y positions
- Create/link/open existing project ideas
- Relations/edges between cards
- Persist layout per project/board context
- Basic filters and navigation to idea detail

## Non-goals for this feature

- Full Miro parity
- Complex freehand drawing
- Mobile full canvas editing
- Realtime multiplayer cursors

## Acceptance baseline

- [ ] Canvas remains simpler than a whiteboard suite
- [ ] Every card can map to a governed project idea
- [ ] Layout persists reliably
- [ ] Core interactions are keyboard/mouse accessible

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `009-brainstorm-web` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
