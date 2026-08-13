# 013 — Approval Engine

**Planned SpecKit name:** `013-approval-engine`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Implement risk-aware automatic, supervised and human-required approval policies for agent/tool actions.

## Dependencies

- `012-agents-skills-runs`
- `004-rbac-membership-invitations`

## In scope

- Levels READ_ONLY/AUTO/SUPERVISED/HUMAN_REQUIRED
- Action classes READ/GENERATE/INTERNAL_WRITE/EXTERNAL_WRITE/DESTRUCTIVE/SECURITY_SENSITIVE
- Approval request lifecycle
- Eligible approver resolution by RBAC
- Single human approval in first release with schema supporting N approvals
- Approve/reject with rationale
- Run continuation/cancellation hooks

## Non-goals for this feature

- Complex quorum UI
- Production deployment approvals
- External workflow engines

## Acceptance baseline

- [ ] External/destructive actions cannot bypass policy
- [ ] Human approval is explicit and auditable
- [ ] Policy resolution is deterministic and tested
- [ ] Schema supports future multi-approval without migration redesign

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `013-approval-engine` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
