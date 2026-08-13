# 020 — Mobile Push

**Planned SpecKit name:** `020-mobile-push`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Implement device registration and push notification delivery behind a replaceable push adapter.

## Dependencies

- `017-notification-center-email`
- `018-mobile-foundation`

## In scope

- Device token registration/revocation
- PushNotificationPort
- Apprise-based adapter assumption documented and replaceable
- FCM/APNs-compatible delivery path as supported by adapter
- Notification deep links
- Per-user/project notification preferences
- Delivery audit/failure handling

## Non-goals for this feature

- Custom push provider infrastructure
- Marketing push campaigns

## Acceptance baseline

- [ ] Push is adapter-based and not coupled to one vendor
- [ ] Revoked devices stop receiving pushes
- [ ] Push respects notification preferences and tenant isolation
- [ ] Failure does not remove in-app notification

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `020-mobile-push` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
