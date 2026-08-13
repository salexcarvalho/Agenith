# 003 — Organization, Workspace & Project

**Planned SpecKit name:** `003-organization-workspace-project`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Create the tenancy hierarchy Organization → Workspace → Project and the project-centric navigation model.

## Dependencies

- `002-identity-authentication`

## In scope

- Organization creation/bootstrap
- Workspace CRUD within organization
- Project CRUD within workspace
- Project visibility PRIVATE/WORKSPACE
- User project switcher and multi-project home
- Tenant-aware query boundaries

## Non-goals for this feature

- RBAC capabilities beyond ownership bootstrap
- Public projects
- Billing

## Acceptance baseline

- [ ] A user can belong to and navigate multiple projects
- [ ] Every project belongs to exactly one workspace and organization
- [ ] Tenant boundaries are enforced server-side
- [ ] Navigation never depends only on client-side filtering

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `003-organization-workspace-project` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
