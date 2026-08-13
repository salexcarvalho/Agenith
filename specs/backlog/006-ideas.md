# 006 — Ideas

**Planned SpecKit name:** `006-ideas`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Implement the human-owned idea lifecycle, collaboration and AI-validation-ready data model without autonomous task creation.

## Dependencies

- `003-organization-workspace-project`
- `004-rbac-membership-invitations`
- `005-i18n-theme-design-system`

## In scope

- Idea CRUD within a project
- Lifecycle DRAFT/PROPOSED/IN_REVIEW/APPROVED/PLANNED/IN_EXECUTION/DONE plus REJECTED/ARCHIVED
- Comments and activity history
- Tags/labels and authorship
- Approval metadata and rationale
- Fields/hooks required for later AI validation

## Non-goals for this feature

- Autonomous task generation
- Spatial brainstorm canvas
- AI provider calls

## Acceptance baseline

- [ ] Humans remain owners of idea decisions
- [ ] Idea status changes are authorized and audited
- [ ] Comments and history preserve collaboration context
- [ ] Model can later attach AI validation artifacts without schema redesign

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `006-ideas` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
