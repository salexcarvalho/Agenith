# 014 — Project Memory

**Planned SpecKit name:** `014-project-memory`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Implement durable project-scoped AI memory with strict isolation and explicit cross-project authorization.

## Dependencies

- `012-agents-skills-runs`
- `013-approval-engine`

## In scope

- Project memory records
- Memory provenance and timestamps
- Retrieval scoped by project
- Explicit cross-project access grant model
- Revoke access
- Agent memory read/write events in audit/run history
- Retention/delete controls

## Non-goals for this feature

- Global semantic memory across all tenants
- Invisible cross-project learning
- Training foundation models

## Acceptance baseline

- [ ] Project A memory is inaccessible from Project B by default
- [ ] Cross-project reads require an explicit authorized grant
- [ ] Every memory item has provenance
- [ ] Deletion and access revocation are enforceable

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `014-project-memory` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
