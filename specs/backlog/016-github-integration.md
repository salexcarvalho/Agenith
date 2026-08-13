# 016 — GitHub Integration

**Planned SpecKit name:** `016-github-integration`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Connect project repositories and support human-controlled GitHub issue drafting, creation and linking.

## Dependencies

- `013-approval-engine`
- `015-speckit-product-integration`

## In scope

- GitHub connection/configuration
- Repository selection per project
- Issue draft from Agenith content
- Create issue after required approval
- Link Agenith task/idea to external issue
- Store external id/url/sync metadata
- Read basic issue state for display
- Agenith remains source of truth initially

## Non-goals for this feature

- Bidirectional conflict resolution
- PR/merge automation
- Remote code execution

## Acceptance baseline

- [ ] No external issue is created without applicable approval
- [ ] External identifiers are durable and auditable
- [ ] GitHub outage does not corrupt Agenith state
- [ ] User understands Agenith is source of truth

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `016-github-integration` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
