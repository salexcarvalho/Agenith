# Implementation Plan: Workspace Navigation & Visual Structural Review

**Branch**: `023-frontend-workspace-review` | **Date**: 2026-08-16 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/023-frontend-workspace-review/spec.md`

## Summary

Every project-navigation item must match reality: Boards, Tasks, and Files get their first web
screens (backend already complete, specs 007/008); Integrations gets reconnected to navigation
(backend and components already complete, spec 016); the separate "AI" nav item is retired in
favor of the existing Runs screen (spec 012); a Settings hub is built from scratch — personal
account (email, in-session password change, display name, avatar) and project/workspace
administration (rename project — new endpoint; rename/archive workspace — reused) — with the
signed-in user's identity surfaced in the topbar next to sign-out. Every screen this feature
touches or adds must use the single token system this session already unified (paper/ink/amber,
Fraunces + Inter), and a minimum design system is documented so future screens have one pattern
instead of improvising. No new services, no new storage backend, no schema change beyond one
additive `user_profiles` table and one new project-rename endpoint.

## Technical Context

**Language/Version**: Python 3.13 (API), TypeScript 5 (web)

**Primary Dependencies**: FastAPI, SQLAlchemy, Alembic, Pydantic (API); React 19, React Router, Vite (web) — all already in use, no new dependency introduced by this feature

**Storage**: PostgreSQL (system of record, feature 010's `user_profiles` addition below); RustFS via the existing S3-compatible storage port (feature 008) reused for avatar uploads

**Testing**: pytest (API, integration + RBAC negative-path per Constitution XVI), Vitest + Testing Library (web)

**Target Platform**: Linux server (Docker Compose, feature 015/022), modern desktop browsers

**Project Type**: Web application — existing `apps/api` (FastAPI modular monolith) + `apps/web` (React SPA), monorepo

**Performance Goals**: No new performance target; matches existing screens (Ideas/Members) already in production use

**Constraints**: No new backend service or storage technology (Constitution VI, XIX); every new screen must render correctly at the desktop breakpoints feature 005 already established; every new endpoint must pass the same RBAC-negative-path bar as feature 004's precedent

**Scale/Scope**: 6 nav items corrected (Boards, Tasks, Files, Integrations, AI→Runs, Settings), 1 new backend module surface (user profile/avatar/password), 1 new endpoint on an existing module (project rename), 1 written minimum design system doc, a full-screen visual audit pass

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Result |
|---|---|---|
| I. Spec-driven | spec.md + clarifications resolved before this plan; tasks.md follows this plan | PASS |
| II. Humans own decisions | Pure UI/backend build; no new autonomous task creation, no approval-engine changes | PASS |
| III. Human-in-the-loop | No new approval-gated action introduced; existing approval flows untouched | PASS (N/A) |
| IV. Tenant/project isolation | Boards/Tasks/Files/project-rename screens enforce the same project-membership check pattern as Ideas/Members (spec 004); user-profile/avatar/password endpoints are user-scoped, not tenant data, no cross-tenant surface | PASS |
| V. API-first | Web consumes only documented REST endpoints; no business rule lives only in the client | PASS |
| VI. Modular monolith | New work lands inside existing `projects`, `identity`, `files` modules; no service extraction | PASS |
| VII. Vendor-neutral domain | Avatar storage goes through the existing `StoragePort` (feature 008), never RustFS-specific calls from domain/application code | PASS |
| VIII. Admin-governed AI | AI surface is reconciled into existing Runs (no new provider/model exposure); org-level AI admin panels (`ai-admin/*`) are untouched, out of scope | PASS (N/A) |
| IX. Agents/skills controlled | Unaffected | PASS (N/A) |
| X. Migration-first | New additive `user_profiles` table via Alembic migration; no hidden Redis/object-storage source of truth | PASS |
| XI. Security by default | Password change requires current password + is rate-limited like login (feature 002 precedent); avatar upload reuses feature 008's validated upload/size/content-type path; project-rename is RBAC-checked (PROJECT_MANAGER, matching archive) | PASS |
| XII. Auditability | Project rename/workspace rename follow the existing (unaudited-attribute-change) precedent already set by workspace rename in feature 003 — no new audit gap introduced beyond what already exists | PASS |
| XIII. i18n | Every new string (Boards/Tasks/Files/Settings/header identity/empty states/errors) ships with both `en-US` and `pt-BR` keys, no hardcoded UI text | PASS (tracked in tasks) |
| XIV. Accessible light/dark | All new screens use the unified token system (tokens.css) from this session's redesign; keyboard focus and empty/error states are a Definition-of-Done item per screen | PASS (tracked in tasks) |
| XV. Docker-first | No deployment-model change | PASS (N/A) |
| XVI. Quality gates | Every new endpoint gets an RBAC-negative-path test (feature 004/Members precedent); web build+typecheck+vitest must stay green | PASS (tracked in tasks) |
| XVII. Backward-compatible contracts | Only additive endpoints; nothing existing changes shape | PASS |
| XVIII. GitHub source-of-truth | Unaffected — Integrations work is nav wiring only, no behavior change | PASS (N/A) |
| XIX. S3-compatible storage | Avatar upload reuses the existing S3-compatible port, not a second storage path | PASS |
| XX. Docs evolve with system | `docs/SESSION-RESUME.md`, nav-related architecture notes, and this spec's own artifacts updated in the same change | PASS (tracked in tasks) |

No violations. Complexity Tracking table is not needed.

## Project Structure

### Documentation (this feature)

```text
specs/023-frontend-workspace-review/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md         # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/            # Phase 1 output
└── tasks.md              # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
apps/api/src/agenith/
├── projects/
│   ├── api/router.py                  # + PATCH /projects/{project_id} (rename)
│   └── application/rename_project.py  # new
├── identity/
│   ├── domain/entities.py             # + UserProfile
│   ├── infrastructure/models.py       # + UserProfileModel (user_profiles table)
│   ├── infrastructure/repository.py   # + UserProfileRepository
│   ├── application/
│   │   ├── get_profile.py             # new — GET /users/me
│   │   ├── update_profile.py          # new — PUT /users/me (display_name)
│   │   ├── change_password.py         # new — POST /auth/change-password (in-session)
│   │   ├── upload_avatar.py           # new — reuses StoragePort
│   │   └── remove_avatar.py           # new
│   └── api/router.py                  # + the above routes under /users/me and /auth
apps/api/migrations/versions/
└── 0018_user_profiles.py              # new — additive table

apps/web/src/
├── features/
│   ├── boards/                        # new — list + column view
│   ├── tasks/                         # new — task detail/move within a board
│   ├── files/                         # new — upload/list/download/delete
│   ├── settings/                      # new — account tab + project/workspace tab
│   │   ├── AccountSettings.tsx
│   │   ├── ProjectWorkspaceSettings.tsx
│   │   └── api/settingsClient.ts
│   └── integrations/                  # existing components — only nav wiring changes
├── shell/
│   ├── routes.tsx                     # NAV_ITEMS corrected per FR-002/FR-010
│   ├── FeaturePage.tsx                # + Boards/Tasks/Files/Settings cases; AI retired
│   └── Topbar.tsx                     # + signed-in user identity (avatar/name) before Log out
└── design-system.md                   # new — FR-012's minimum design system doc
```

**Structure Decision**: Existing monorepo layout (`apps/api`, `apps/web`) is unchanged. Every new
backend concern lands inside its existing owning module (`projects`, `identity`) — no new module,
no service extraction, per Constitution VI.

## Complexity Tracking

*No Constitution violations — table not needed.*
