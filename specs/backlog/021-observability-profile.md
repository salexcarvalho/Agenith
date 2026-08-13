# 021 — Observability Profile

**Planned SpecKit name:** `021-observability-profile`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Provide an optional operations profile for metrics, tracing and dashboards without making it mandatory for basic self-hosting.

## Dependencies

- `001-foundation-monorepo-infra`

## In scope

- OpenTelemetry instrumentation hooks
- Metrics endpoint
- Optional Compose profile for Prometheus/Grafana
- Trace backend/profile choice documented
- Dashboards for API/worker/basic infra
- Correlation/request/run identifiers
- Operational docs

## Non-goals for this feature

- Mandatory heavyweight stack
- Full enterprise SIEM

## Acceptance baseline

- [ ] Core system runs without observability profile
- [ ] Profile can be enabled without application code changes
- [ ] No secrets/PII are exported by default
- [ ] Agent runs can be correlated with system telemetry

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `021-observability-profile` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
