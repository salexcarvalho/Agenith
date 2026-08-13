# 005 — i18n, Theme & Design System

**Planned SpecKit name:** `005-i18n-theme-design-system`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Establish bilingual UI, light/dark themes, design tokens and the reusable application shell.

## Dependencies

- `001-foundation-monorepo-infra`

## In scope

- pt-BR and en-US translation infrastructure
- No hardcoded user-facing copy in feature components
- Light/dark/system theme preference
- Design tokens and reusable primitives
- Responsive sidebar/topbar/project navigation shell
- Accessibility baseline and keyboard focus states

## Non-goals for this feature

- Complete component library
- Marketing website
- Custom user themes

## Acceptance baseline

- [ ] Language can be switched without code changes
- [ ] Theme persists per user/device policy
- [ ] Core shell works desktop/tablet
- [ ] Shared tokens are reusable by web and mobile where appropriate

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `005-i18n-theme-design-system` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
