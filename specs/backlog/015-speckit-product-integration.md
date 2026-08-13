# 015 — SpecKit Product Integration

**Planned SpecKit name:** `015-speckit-product-integration`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Allow Agenith to prepare and export human-approved project context/artifacts suitable for external SpecKit workflows.

## Dependencies

- `006-ideas`
- `007-boards-tasks`
- `012-agents-skills-runs`
- `013-approval-engine`

## In scope

- Spec-ready context builder
- Export idea/decision/architecture context
- Draft specification assistance
- Artifacts/templates compatible with external SpecKit use
- Version/export history
- Human approval before final export
- Clear boundary: Agenith does not execute the developer Claude Code environment

## Non-goals for this feature

- Running Claude Code remotely
- Calling /speckit.tasks autonomously
- Autonomous implementation

## Acceptance baseline

- [ ] Export reflects approved project state
- [ ] AI may assist writing but does not independently define project tasks
- [ ] Artifacts are reproducible/versioned
- [ ] External developer remains responsible for SpecKit execution

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `015-speckit-product-integration` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
