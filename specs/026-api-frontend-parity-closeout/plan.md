# Implementation Plan: API-Frontend Parity Closeout

**Branch**: `026-api-frontend-parity-closeout` | **Date**: 2026-08-16 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/026-api-frontend-parity-closeout/spec.md`

## Summary

Wire eight already-tested backend endpoints (feature 004/006/007/011/013/014's contracts) into
the existing React web client. No backend change. Each item is: an API client function (fetch
wrapper matching the file's existing convention), a small UI addition to an existing component
(no new pages/routes), and `en-US`/`pt-BR` i18n keys. RBAC is enforced only server-side, as
already implemented — the client conditionally renders controls based on data the server already
returns (role/author id/capability-shaped responses), never invents a client-side permission
check that could diverge from the server.

## Technical Context

**Language/Version**: TypeScript, React 18 (existing `apps/web` stack, no version change)

**Primary Dependencies**: None new — reuses `fetch`, existing `Button`/`ds-dialog` design-system components, `useLocaleContext`

**Storage**: N/A (no schema change — confirmed by grepping `apps/api/src/agenith/**/api/router.py` for all eight target routes before writing this plan; every one already exists and is covered by backend tests)

**Testing**: Vitest + Testing Library (existing `apps/web/tests/` convention, mocked `fetch`)

**Target Platform**: Web browser (existing `apps/web` SPA) — mobile is unaffected/out of scope

**Project Type**: Web frontend-only change within the existing modular monolith's `apps/web`

**Performance Goals**: N/A — no new network round-trip pattern, reuses existing request shapes

**Constraints**: Must not alter any backend route, response shape, or RBAC rule (spec Assumption: "No new backend routes")

**Scale/Scope**: 8 gaps, ~10 frontend files touched (client modules + components), 0 backend files

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Spec-Driven Development** — PASS. spec.md (026) precedes implementation.
- **II/III. Human control, human-in-the-loop** — PASS. Approval cancellation (US2) strengthens human control (initiator can retract before an approver acts); no AI-autonomous action introduced.
- **IV. Tenant and project isolation** — PASS. Every new client call hits an endpoint whose server-side authorization already enforces Organization/Workspace/Project scoping; no new cross-tenant read path.
- **V. API-first architecture** — PASS by construction — this feature's entire purpose is making the web client consume contracts that already exist, not inventing UI-only logic.
- **XI. Security by default** — PASS. No new capability check is written client-side as authoritative; visibility conditionals mirror server responses (author id match, role field), and the server remains fail-closed regardless of what the client renders.
- **XII. Auditability** — PASS. All eight underlying endpoints already write their own audit trail (invitation/role/comment/approval/memory events); no new audit surface needed.
- **XIII. Internationalization** — PASS. FR-012 mandates `en-US`/`pt-BR` for every new string.
- **XIV. Accessible light/dark UI** — PASS. Reuses existing design-system components (`Button`, `ds-dialog`) already validated for theme/keyboard/focus in feature 023.
- **XVI. Quality gates** — PASS. Plan includes Vitest coverage per gap (author-vs-non-author visibility is the RBAC-shaped negative-path test class here, since real authorization is server-side).
- **XVII. Backward-compatible contracts** — PASS. Zero backend contract change.

No violations. Complexity Tracking table omitted.

## Project Structure

### Documentation (this feature)

```text
specs/026-api-frontend-parity-closeout/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md         # Phase 1 output (states "no new entities")
├── quickstart.md         # Phase 1 output
├── contracts/            # Phase 1 output (maps to EXISTING backend contracts, none new)
└── tasks.md              # Phase 2 output (/speckit-tasks)
```

### Source Code (repository root)

```text
apps/web/src/
├── auth/
│   └── AuthShell.tsx                          # + "sign out everywhere" action (US4)
├── features/
│   ├── members/
│   │   ├── WorkspaceMembers.tsx                # + role-edit dialog (US1)
│   │   └── api/membersClient.ts                # + updateWorkspaceMember
│   ├── ideas/
│   │   ├── IdeaDetail.tsx                      # + edit form, transition control, comment edit/delete (US1)
│   │   └── api/ideasClient.ts                  # + updateIdea, transitionIdea, updateIdeaComment, deleteIdeaComment
│   ├── tasks/
│   │   ├── TaskDetail.tsx                      # + comment edit/delete (US2)
│   │   └── api/tasksClient.ts                  # + updateTaskComment, deleteTaskComment
│   ├── approvals/
│   │   ├── ApprovalInbox.tsx or RequestDetail   # + cancel action, initiator-only (US2)
│   │   └── api/approvalsClient.ts               # + cancelRequest
│   ├── agents/
│   │   ├── MemoryGrantPanel.tsx (or new MemoryRecordsList.tsx)  # + delete record, cross-project review (US3)
│   │   └── api/agentsClient.ts                  # + deleteMemoryRecord, fetchMemoryFrom
│   └── ai-admin/
│       ├── ProjectUsageReport.tsx (new)         # US3
│       └── api/aiAdminClient.ts                 # + fetchProjectUsage
└── i18n/messages.ts                             # + en-US/pt-BR keys for every item above
```

**Structure Decision**: No new top-level feature directory — every gap belongs to an existing
feature folder whose API client and primary component already exist; this is additive work
inside those files, matching Constitution VI (no new module boundary without justification).

## Complexity Tracking

*No Constitution violations — table omitted.*
