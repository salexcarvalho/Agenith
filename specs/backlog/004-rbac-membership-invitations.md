# 004 — RBAC, Membership & Invitations

**Planned SpecKit name:** `004-rbac-membership-invitations`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Implement project/workspace membership, roles, capabilities and the Project Manager approval flow for invitations.

## Dependencies

- `003-organization-workspace-project`

## In scope

- Workspace and project memberships
- Built-in roles and capability checks
- Member-generated project invitations
- Project Manager approval/rejection
- Invitation acceptance that creates minimum workspace association plus project membership
- Invitation expiry/cancel/revoke
- Authorization audit trail

## Non-goals for this feature

- Custom role builder UI
- Cross-organization invitations
- SCIM

## Acceptance baseline

- [ ] A member may invite, but access is not granted before Project Manager approval
- [ ] Authorization is enforced in the API/domain layer
- [ ] A user may participate in multiple projects
- [ ] Invitation lifecycle is auditable

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `004-rbac-membership-invitations` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
