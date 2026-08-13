# 022 — Hardening, Backup & Release

**Planned SpecKit name:** `022-hardening-backup-release`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Prepare Agenith for production self-hosting with backup/restore, security hardening and repeatable versioned releases.

## Dependencies

- `001-foundation-monorepo-infra`
- `002-identity-authentication`
- `008-files-storage`
- `017-notification-center-email`
- `021-observability-profile`

## In scope

- PostgreSQL backup/restore procedure
- RustFS/object backup strategy
- Redis recovery expectations documented
- Production Compose hardening
- Secrets and TLS deployment guidance
- Dependency/container security scanning
- Database migration release procedure
- Versioned Docker image/tag strategy
- Release checklist and rollback plan

## Non-goals for this feature

- Managed cloud service
- Kubernetes requirement
- Zero-downtime multi-region platform

## Acceptance baseline

- [ ] A clean server can install without code edits
- [ ] Backup restore is tested/documented
- [ ] Production uses versioned artifacts rather than unpinned main
- [ ] Security/release checklist blocks known critical gaps

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `022-hardening-backup-release` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
