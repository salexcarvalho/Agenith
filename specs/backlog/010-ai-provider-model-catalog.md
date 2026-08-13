# 010 — AI Provider & Model Catalog

**Planned SpecKit name:** `010-ai-provider-model-catalog`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Implement BYOK provider configuration and an administrator-managed catalog of models users are allowed to choose.

## Dependencies

- `004-rbac-membership-invitations`
- `008-files-storage`

## In scope

- Provider registry for OpenAI/Anthropic/Google/NVIDIA extensibility
- Encrypted API credentials
- Global configuration plus workspace override
- Admin model catalog with enabled/disabled state
- Model capabilities metadata
- User selects only from enabled models
- Secret rotation/update flow

## Non-goals for this feature

- AI gateway execution
- Agent runs
- Automatic provider discovery as source of truth

## Acceptance baseline

- [ ] Raw provider keys are never returned after save
- [ ] Users cannot invoke unapproved models
- [ ] Catalog changes are auditable
- [ ] Provider/model design is adapter-based

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `010-ai-provider-model-catalog` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
