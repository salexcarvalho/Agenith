# 018 — Mobile Foundation

**Planned SpecKit name:** `018-mobile-foundation`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Create the React Native + Expo application foundation with auth, navigation, theme/i18n and shared API integration.

## Dependencies

- `002-identity-authentication`
- `003-organization-workspace-project`
- `005-i18n-theme-design-system`

## In scope

- Expo app structure
- Authentication/session handling
- Project/workspace navigation
- pt-BR/en-US
- Light/dark/system theme
- Shared API client/contracts where viable
- Secure local token storage
- Basic error/offline states

## Non-goals for this feature

- Full brainstorm canvas
- Push notifications
- Complete feature parity

## Acceptance baseline

- [ ] Mobile can securely authenticate and navigate user projects
- [ ] API behavior matches web contracts
- [ ] Theme/language behave consistently
- [ ] Secrets/tokens use platform-secure storage

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `018-mobile-foundation` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
