# Cross-spec validation matrix — 2026-08-16

This is the execution record for T026. `AUTOMATED PASS` means the scenario's contract and
negative paths passed in the complete API/web/mobile suites; it is not relabeled as a manual or
external-system pass. `BLOCKED` remains open and prevents the corresponding prior spec from being
called accepted.

| Spec | Evidence executed | Result |
|---|---|---|
| 004 RBAC | API membership/invitation/audit suite, including non-enumeration | AUTOMATED PASS |
| 005 i18n/theme | Web locale/theme/focus/responsive suites; authenticated inventory previously recorded | PASS |
| 006 Ideas | API lifecycle/concurrency/isolation plus web/mobile mutation suites | AUTOMATED PASS |
| 007 Boards/Tasks | API contracts plus authenticated Board→column→Task browser journey | PASS |
| 008 Files | API real-adapter lifecycle suite and web component lifecycle | AUTOMATED PASS |
| 009 Brainstorm | API isolation plus web create/drag/filter/navigation suites | AUTOMATED PASS |
| 010 Provider catalog | API capability/masking/fail-closed suite and web components | AUTOMATED PASS |
| 011 AI usage/cost | API gateway/usage/pricing/dashboard plus web cost labeling | AUTOMATED PASS |
| 012 Agents/runs | API enable/run/timeline/memory suite and selectable web timeline | AUTOMATED PASS |
| 013 Approvals | API policy/floor/self-approval/audit suite and web decision components | AUTOMATED PASS |
| 014 Memory | API provenance/isolation/grant/retention suite and web controls | AUTOMATED PASS |
| 015 SpecKit | API approved-context/suggestion/export/version suite and composed web flow | AUTOMATED PASS |
| 016 GitHub | API mocked-adapter/RBAC/recovery suite and complete reachable web composition | AUTOMATED PASS; real GitHub credential not exercised |
| 017 Notifications | API in-app/email/failure/preferences suite and composed web flow | AUTOMATED PASS |
| 018 Mobile foundation | mobile auth/secure-store/tenancy/locale/theme/error suites | AUTOMATED PASS |
| 019 Mobile work | mobile ideas/tasks/approvals/activity/AI suites | AUTOMATED PASS |
| 020 Mobile push | registration/failure/isolation plus real-parent deep-link tests | AUTOMATED PASS; simulated adapter |
| 021 Observability | API observability suite and enabled/disabled Compose artifacts | AUTOMATED PASS; destructive live failure drill not repeated |
| 022 Hardening | migration order, prod config, concurrent backup/restore and 15 gate tests | PARTIAL; clean host, GHCR publish and real rollback need external environment/push authority |
| 023 Workspace review | six-scenario record, full gates and feature-024 authoring closure | PASS |

## Gate evidence

- API: 735 passed on disposable PostgreSQL; Ruff clean for `src tests`; mypy clean for 326 files.
- Web: production build passed; 55 files / 131 tests passed.
- Mobile: TypeScript passed; 36 suites / 62 tests passed.
- Operations: concurrent source ended at 6,600 rows and restored MVCC snapshot contained 6,212;
  migration service exited successfully before API start; rendered production Compose contains no
  source bind mounts; scan/release structural fixtures 15/15 passed.

## Explicit blockers

- `computer-use` could not start (`orca-ide: bad option: --no-sandbox`), and no Chrome DevTools
  MCP surface was available, so new feature-024 routes lack a fresh final screenshot inventory.
- T016/T028/T030/T038 of feature 022 require a clean external host and/or pushing a test tag and
  images. No commit/push authority was granted, so these remain open.
