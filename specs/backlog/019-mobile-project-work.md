# 019 — Mobile Project Work

**Planned SpecKit name:** `019-mobile-project-work`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Add the primary mobile collaboration workflows: ideas, tasks, boards, comments and approvals.

## Dependencies

- `018-mobile-foundation`
- `006-ideas`
- `007-boards-tasks`
- `013-approval-engine`

## In scope

- List/detail/create/edit ideas
- Comments
- Task list/detail/edit
- Move tasks between columns with mobile-friendly interaction
- Approval inbox and approve/reject
- Project activity summaries
- AI-assisted writing entry points where supported

## Non-goals for this feature

- Full spatial brainstorm editing
- Advanced board administration

## Acceptance baseline

- [ ] Mobile supports useful daily project work without desktop
- [ ] Approval actions preserve human intent and audit
- [ ] Task/idea mutations respect RBAC
- [ ] Interactions remain usable on small screens

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `019-mobile-project-work` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
