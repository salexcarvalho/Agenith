# 011 — AI Gateway, Usage & Cost

**Planned SpecKit name:** `011-ai-gateway-usage-cost`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Create the unified AI invocation gateway, provider adapters and auditable usage/cost estimation.

## Dependencies

- `010-ai-provider-model-catalog`

## In scope

- Unified chat/stream interface
- Provider adapters for configured initial providers
- Timeout/retry/error normalization
- Usage capture: provider/model/input/output/time
- Estimated cost calculation using admin-maintained pricing metadata
- Usage by user/project/agent/skill
- Basic usage/cost dashboard

## Non-goals for this feature

- Autonomous task creation
- AI billing/charging users
- Agent orchestration

## Acceptance baseline

- [ ] All AI traffic flows through gateway
- [ ] Every completed invocation records usage when provider returns it
- [ ] Cost is clearly labeled estimate
- [ ] Project isolation applies to logs and usage

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `011-ai-gateway-usage-cost` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
