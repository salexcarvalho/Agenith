# 007 — Boards & Tasks

**Planned SpecKit name:** `007-boards-tasks`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Implement multiple project boards, configurable columns and human-managed tasks with collaboration primitives.

## Dependencies

- `003-organization-workspace-project`
- `004-rbac-membership-invitations`
- `005-i18n-theme-design-system`

## In scope

- Multiple boards per project
- Board columns with ordering and optional WIP limit
- Task CRUD and movement
- Priority, assignee, due date, labels
- Checklists, comments and dependencies
- Task links back to originating idea when applicable
- Activity/audit events

## Non-goals for this feature

- Epic/story hierarchy
- Automatic AI task generation
- Advanced workflow automation

## Acceptance baseline

- [ ] A project can own multiple independent boards
- [ ] Task movement is ordered and concurrency-safe
- [ ] Tasks remain human-created/approved
- [ ] Permissions apply consistently to boards, tasks, comments and moves

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `007-boards-tasks` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
