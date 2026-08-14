# Implementation Plan: Mobile Project Work

**Branch**: `019-mobile-project-work` | **Date**: 2026-08-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/019-mobile-project-work/spec.md`

## Summary

Extends the mobile app (018) with Idea list/detail/edit/comment screens (006), Task list/detail/
edit/move screens (007), an approval inbox (013), activity summaries, and AI-writing-assistance
entry points (012). Introduces zero new backend endpoints — every mutation calls the exact same API
routes Web uses, inheriting RBAC/audit/approval enforcement by construction rather than
reimplementing any of it on the client.

## Technical Context

**Language/Version**: TypeScript, React Native (Expo, per 018's established stack).

**Primary Dependencies**: 018's existing `src/api/client.ts`, `src/auth/`, `src/i18n/`, `src/theme/`
(all reused as-is). No new dependency — list/detail/editor UI and a "move to column" action
sheet/picker are standard React Native components, no specialized drag-and-drop or gesture library
needed since FR-008 explicitly does not require desktop-style drag-and-drop.

**Storage**: No new backend storage — this feature is mobile-client-only, consuming 006/007/012/
013's existing tables/endpoints. No new local device storage beyond 018's existing session-token
SecureStore usage.

**Testing**: React Native Testing Library (018's established mobile test pattern).

**Target Platform**: iOS and Android via Expo (018's established target).

**Project Type**: Mobile application — extends `apps/mobile/` (018), no backend changes.

**Performance Goals**: No new performance target.

**Constraints**: FR-008/FR-011 require the mobile Task-move and approval-decision actions produce
byte-identical server-side effects to Web's equivalent actions — no client-side reimplementation of
WIP-limit logic, self-approval checks, or any other business rule (Constitution VII, "do not
duplicate business rules in the app" per `docs/architecture/MOBILE.md`). FR-018 requires touch-
appropriate sizing/layout for all interactive elements.

**Scale/Scope**: Extends `apps/mobile/` with new screens/routes for Ideas, Tasks/Boards, Approvals,
and Activity — no new backend module, no new `apps/mobile/src/` infrastructure beyond what 018
already established.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | FR-013 requires explicit acceptance of AI-suggested content, mirroring 015/016's pattern |
| III | Human-in-the-loop is a domain primitive | Pass | FR-010/FR-011 route approval decisions through 013's existing human-decision machinery unchanged |
| IV | Tenant and project isolation | Pass | All list/detail views are server-filtered by the same RBAC 006/007/013 already enforce — no client-side-only filtering |
| V | API-first architecture | Pass | This feature is a direct proof point of API-first design — zero new backend surface, 100% reuse of existing contracts (FR-017) |
| VI | Modular monolith before microservices | N/A | Mobile remains a separate deployable client, unchanged from 018 |
| VII | Domain rules do not depend on vendors | Pass | No business logic duplicated client-side (WIP limits, self-approval, RBAC all stay server-enforced) |
| VIII | Administrator-governed AI | N/A | AI governance itself is unchanged — this feature only adds a UI trigger into 012's already-governed capability |
| IX | Agents and skills are controlled capabilities | Pass | FR-013 reuses 012's fixed catalog/GENERATE-only boundary as-is, introduces nothing new |
| X | Data changes are migration-first | N/A | No backend data changes in this feature |
| XI | Security by default | Pass | FR-017's "same endpoints, same RBAC" guarantee is this feature's central security property |
| XII | Auditability and traceability | Pass | FR-010's approval decisions produce the same audit entries as Web (013's existing mechanism, untouched) |
| XIII | i18n from first UI implementation | Pass | Reuses 018's i18n foundation for all new screens |
| XIV | Accessible light/dark UI | Pass | Reuses 018's theme foundation; FR-018 adds touch-target accessibility on top |
| XV | Docker-first self-hosting | N/A | Not applicable to mobile client |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | Introduces zero new backend contracts (SC-005) |
| XVIII | Source-of-truth is explicit | Pass | Mobile holds no authoritative state — reuses 018's precedent |
| XIX | Storage is S3-compatible by contract | N/A | Not applicable |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/019-mobile-project-work/
├── plan.md
├── research.md
├── data-model.md          # notes no new backend entities
├── quickstart.md
├── contracts/              # documents which EXISTING 006/007/012/013 endpoints mobile consumes
└── tasks.md
```

### Source Code (repository root)

```text
apps/mobile/app/(tabs)/.../projects/[projectId]/
├── ideas/
│   ├── index.tsx            # list (FR-001)
│   ├── [ideaId].tsx          # detail + comments (FR-002, FR-004)
│   └── new.tsx                # create (FR-003)
├── boards/[boardId]/
│   ├── index.tsx             # Task/column view (FR-005)
│   └── tasks/[taskId].tsx     # detail + move action (FR-006, FR-007, FR-008)
├── approvals/
│   └── index.tsx              # inbox + decide (FR-009, FR-010)
└── activity/
    └── index.tsx               # summary (FR-012)

apps/mobile/src/
├── ideas/                     # API calls, hooks
├── tasks/
├── approvals/
├── activity/
└── ai-assist/                  # AI-writing-assistance trigger component (FR-013), reusable
                                # across Idea/Task editors

apps/mobile/__tests__/
├── ideas/
├── tasks/
├── approvals/
└── activity/
```

**Structure Decision**: Extends `apps/mobile/` (018) with feature-specific route/source directories
mirroring the Web frontend's own feature-oriented structure (005/009's precedent) adapted to Expo
Router's file-based convention. `ai-assist/` is a shared, reusable trigger component rather than
duplicated per-screen, since the same "request assistance → review → accept/decline" interaction
pattern applies identically to both Idea and Task editors.

## Testing Strategy

Per Constitution V/VII/XI/XII and FR-003/FR-008/FR-010/FR-011/FR-013/FR-017, tests are required.
Minimum scenarios beyond standard positive-path rendering:

1. **RBAC-denied mutation reflected correctly**: a member without edit permission sees the same
   server-side denial Web would show, not a client-side-only disabled state that could be bypassed
   (FR-003, FR-005 scenario 5, SC-001).
2. **Task move produces identical server effect**: a move via the mobile interaction produces the
   same atomic check-and-move result (success, 409-conflict, or WIP-limit rejection) as Web's move
   action against the same fixture (FR-008, SC-002).
3. **Approval decision parity**: an approval/rejection from mobile produces the same audit entry
   and self-approval enforcement as Web (FR-010, FR-011, SC-003).
4. **AI suggestion requires acceptance**: suggested content never affects Idea/Task content without
   explicit acceptance (FR-013, SC-004).
5. **AI-assistance failure resilience**: a failed assistance request does not block manual content
   entry (FR-014).
6. **No new backend endpoint**: a code-structure/contract test confirms this feature's mobile API
   calls target only pre-existing 006/007/012/013 routes (FR-017, SC-005).
7. **No Board-administration exposure**: a check confirms no column-creation/WIP-limit-configuration
   UI exists in the mobile app (FR-015).
8. **No brainstorm-canvas exposure**: a check confirms no spatial-canvas UI exists in the mobile app
   (FR-016).

## Complexity Tracking

*No violations — table omitted.*
