# Initial Spec Backlog

Agenith uses **one active/materialized SpecKit feature at a time**. Future features are planned as briefs under `specs/backlog/` and should only become `specs/<NNN-feature-name>/` when `/speckit.specify` is started for that feature.

This prevents future placeholder directories from interfering with SpecKit numbering/branch management.

1. `001-foundation-monorepo-infra` — monorepo, API/Web shells, PostgreSQL, Redis, RustFS, Compose, health/logging, CI foundation. **ACTIVE / SEEDED**
2. `002-identity-authentication` — user auth, verification, reset, sessions. → `specs/backlog/002-identity-authentication.md`
3. `003-organization-workspace-project` — tenancy hierarchy and navigation. → `specs/backlog/003-organization-workspace-project.md`
4. `004-rbac-membership-invitations` — roles/capabilities, Project Manager approval flow. → `specs/backlog/004-rbac-membership-invitations.md`
5. `005-i18n-theme-design-system` — en-US/pt-BR, theme, shell/design tokens. → `specs/backlog/005-i18n-theme-design-system.md`
6. `006-ideas` — idea lifecycle, comments, validation-ready model. → `specs/backlog/006-ideas.md`
7. `007-boards-tasks` — multiple boards, columns, tasks/checklists/comments. → `specs/backlog/007-boards-tasks.md`
8. `008-files-storage` — RustFS/S3 adapter, attachments, access policies. → `specs/backlog/008-files-storage.md`
9. `009-brainstorm-web` — simplified spatial canvas and idea linkage. → `specs/backlog/009-brainstorm-web.md`
10. `010-ai-provider-model-catalog` — BYOK, encrypted credentials, admin model catalog. → `specs/backlog/010-ai-provider-model-catalog.md`
11. `011-ai-gateway-usage-cost` — provider adapters, telemetry/cost estimation. → `specs/backlog/011-ai-gateway-usage-cost.md`
12. `012-agents-skills-runs` — built-in catalog, runs/steps/artifacts. → `specs/backlog/012-agents-skills-runs.md`
13. `013-approval-engine` — policies and human approvals. → `specs/backlog/013-approval-engine.md`
14. `014-project-memory` — project-scoped memory and isolation. → `specs/backlog/014-project-memory.md`
15. `015-speckit-product-integration` — prepare/export SpecKit-ready context/artifacts. → `specs/backlog/015-speckit-product-integration.md`
16. `016-github-integration` — repository connection, issue draft/create/link. → `specs/backlog/016-github-integration.md`
17. `017-notification-center-email` — in-app + SMTP. → `specs/backlog/017-notification-center-email.md`
18. `018-mobile-foundation` — Expo app, auth, navigation, shared API. → `specs/backlog/018-mobile-foundation.md`
19. `019-mobile-project-work` — ideas/tasks/boards/comments/approvals. → `specs/backlog/019-mobile-project-work.md`
20. `020-mobile-push` — device registration + push adapter. → `specs/backlog/020-mobile-push.md`
21. `021-observability-profile` — optional OTel/Prometheus/Grafana stack. → `specs/backlog/021-observability-profile.md`
22. `022-hardening-backup-release` — backup/restore, security hardening, production release. → `specs/backlog/022-hardening-backup-release.md`
23. `044-commit-before-response` — fronteira de transação: nenhuma resposta 2xx antes do commit. **IMPLEMENTADA** (2026-08-24, ADR-0016) → `specs/044-commit-before-response/` (brief original em `specs/backlog/044-commit-before-response.md`, evidência em `docs/GAP-ANALYSIS.md` §2.3)
