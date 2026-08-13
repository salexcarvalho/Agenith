# 008 — Files & Storage

**Planned SpecKit name:** `008-files-storage`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Introduce a storage abstraction backed by S3-compatible RustFS for secure attachments and artifacts.

## Dependencies

- `001-foundation-monorepo-infra`
- `003-organization-workspace-project`

## In scope

- StoragePort abstraction
- S3 adapter configured for RustFS
- Buckets/prefix policy by environment and tenant
- Presigned upload/download flow
- Attachment metadata in PostgreSQL
- Size/type limits and safe filenames
- Delete/retention behavior

## Non-goals for this feature

- Video streaming pipeline
- Public CDN
- Large dataset management

## Acceptance baseline

- [ ] Domain code has no RustFS-specific dependency
- [ ] Private files require authorized access
- [ ] Credentials stay server-side
- [ ] Storage can be swapped for another S3-compatible backend

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `008-files-storage` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
