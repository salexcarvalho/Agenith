# 017 — Notification Center & Email

**Planned SpecKit name:** `017-notification-center-email`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Implement in-app notifications and SMTP email delivery for collaboration, security and approval events.

## Dependencies

- `004-rbac-membership-invitations`
- `013-approval-engine`

## In scope

- Notification inbox
- Read/unread state
- Notification preferences baseline
- SMTP adapter
- Email verification/reset/invite/approval notifications
- Retry/failure status
- Localized templates pt-BR/en-US

## Non-goals for this feature

- Slack/Teams/Discord
- Mobile push
- Marketing campaigns

## Acceptance baseline

- [ ] Security-sensitive messages are delivered through configured channel
- [ ] Templates are internationalized
- [ ] Email failure does not lose in-app notification
- [ ] No secrets appear in notification payloads

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `017-notification-center-email` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
