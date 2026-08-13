# 012 — Agents, Skills & Runs

**Planned SpecKit name:** `012-agents-skills-runs`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Implement the fixed built-in agent/skill catalog plus observable execution runs, steps and artifacts.

## Dependencies

- `011-ai-gateway-usage-cost`
- `006-ideas`

## In scope

- Versioned built-in agents
- Versioned built-in skills
- No arbitrary end-user agent creation
- Enable/configure agents and skills within permitted scopes
- Orchestrator for planning/delegation suggestions
- AgentRun/Step/Event/Artifact model
- Run timeline UI
- Per-project memory hooks without cross-project reads by default

## Non-goals for this feature

- Remote Claude Code execution
- Arbitrary user-uploaded executable skills
- Autonomous implementation

## Acceptance baseline

- [ ] Agent behavior is catalog-controlled and versioned
- [ ] Runs are inspectable end-to-end
- [ ] Agent output is advisory unless a later approved action is invoked
- [ ] Contributors can propose catalog changes through repository workflow

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `012-agents-skills-runs` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
