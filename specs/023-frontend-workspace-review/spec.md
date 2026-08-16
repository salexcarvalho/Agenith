# Feature Specification: Workspace Navigation & Visual Structural Review

**Feature Branch**: `023-frontend-workspace-review`

**Created**: 2026-08-15

**Status**: Draft

**Input**: User description: "Precisamos fazer uma revisão completa da área de trabalho antes de considerar o sistema pronto para validação. Atualmente, existem funcionalidades essenciais que simplesmente não estão disponíveis ou não foram implementadas corretamente. Na área de trabalho, não encontro acesso às seguintes áreas: Quadros, Tarefas, IA, Integrações, Arquivos, Configurações. Além disso, no canto superior direito, próximo ao botão Sair, deveria existir a identificação do usuário logado, preferencialmente com avatar, nome e acesso ao perfil/configurações da conta. [...] a interface está inconsistente, existem componentes quebrando, problemas de responsividade, espaçamentos inadequados, desalinhamentos e telas que claramente ainda não possuem acabamento suficiente para uso real. [...] Eu preciso conseguir criar e administrar um projeto de ponta a ponta, incluindo quadros, tarefas, IA, integrações, arquivos e configurações."

## Context from this session's audit

Before this spec was written, the following was confirmed by direct inspection of the running application and its source (not assumed):

- **Boards & Tasks**: backend complete (spec 007, 007-boards-tasks), zero web UI. The web app has no `boards` or `tasks` feature directory at all.
- **AI**: backend complete (specs 010/011), only organization-admin panels exist (`ai-admin/*`: provider catalog, pricing metadata, usage dashboard). There is no project-facing surface where a user asks an AI assistant something as part of doing their work — the `AI` nav item has never had a screen.
- **Integrations (GitHub)**: backend complete (spec 016) and the web components already exist (`ConnectionPanel`, `RepositoryLinkSelector`, `IssueDraftReview`, tested), but the navigation config marks `Integrations` as unavailable — they were built but never linked into the workspace.
- **Files**: backend complete (spec 008), zero web UI.
- **Settings / account**: does not exist at any layer. There is no `GET /users/me`, no avatar field on the `User` entity, no in-session password change (only the forgot-password-by-email flow), and no web screen. The `Settings` nav item was marked available from feature 005 onward without ever being backed by anything.
- **Signed-in user identity in the header**: never existed in any prior spec; blocked on the same account/profile gap as Settings.
- **Members**: was in the same broken state (nav marked available, zero screen, and the API never exposed the listing the repository layer already supported) until it was fixed in this same session — cited here as the precedent this feature should match: a nav item is only marked available once a real screen, backed by a real endpoint, exists.
- **Visual system**: mid-session, the pre-auth screen, the app shell (topbar/sidebar/theme switcher/language switcher) and design tokens were redesigned onto a single token system (paper/ink/amber palette, Fraunces + Inter typefaces). Screens that don't exist yet obviously never received this treatment; this feature must decide whether that base is the one to extend or whether it needs to be revisited before more screens are built on top of it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See and reach every module the product promises (Priority: P1)

A signed-in project member opens the workspace and sees, in the project navigation, every module the product is meant to offer for managing a project end-to-end. Every item that has a real screen behind it is clickable and works; every item that genuinely isn't built yet is honestly marked as not available, matching what a `/speckit-converge`-style audit of backend vs. frontend finds — never the other way around (an item must never claim to be available with nothing behind it).

**Why this priority**: This is the blocking complaint — the user cannot evaluate a project-management product when the sections that do the actual project work (Boards, Tasks, Files) are invisible, and sections that already work end-to-end (Integrations) are hidden behind a stale flag. Nothing else in this feature matters if navigation itself doesn't reflect reality.

**Independent Test**: Can be fully tested by signing in, opening a project with existing data, and clicking through every navigation item — each either opens a working screen or is clearly labeled unavailable, with no dead clicks and no blank pages under a claimed-available label.

**Acceptance Scenarios**:

1. **Given** a project the signed-in user belongs to, **When** they open the workspace, **Then** every navigation item that is marked available opens a screen showing real data for that project (not a bare heading).
2. **Given** the GitHub integration backend and its web components already exist, **When** the audit in this feature runs, **Then** `Integrations` is reclassified as available and reachable from navigation without rebuilding anything already built.
3. **Given** Boards, Tasks, and Files have a complete backend but no web screen, **When** this feature ships, **Then** each has a working list/detail screen reachable from navigation, scoped to the signed-in user's project membership the same way Ideas and Members already are.
4. **Given** the existing `Runs` screen already covers agent catalog, starting a run, and the run timeline, **When** this feature ships, **Then** the separate `AI` navigation item is retired (no duplicate or empty AI screen remains) and `Runs` is the single project-facing AI surface.
5. **Given** an item genuinely has no backend and no screen (e.g. Settings, before this feature builds it), **When** a user hovers or clicks it, **Then** it is visibly marked as not yet available rather than silently rendering nothing.

---

### User Story 2 - Know who is signed in, and reach account settings (Priority: P2)

While using the workspace, a signed-in user can see their own identity (at minimum their email; an avatar and display name if those exist) next to the sign-out control, and can reach a real account/settings screen from there — not a placeholder.

**Why this priority**: Named directly in the complaint as a missing, expected piece of any authenticated application chrome. It depends on the account-profile backend work also introduced by this feature, so it naturally follows Boards/Tasks/Files/Integrations (P1) which need no new backend beyond wiring.

**Independent Test**: Can be fully tested by signing in and confirming the topbar shows the current user's identity and that clicking it reaches a working account screen where at minimum the user's email is visible and their password can be changed while signed in.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they look at the topbar, **Then** they see their own identity (email at minimum) next to the sign-out control, not just a bare "Log out" button.
2. **Given** a signed-in user on the account/settings screen, **When** they submit their current password and a new one, **Then** their password is changed without needing the forgot-password email flow.
3. **Given** a signed-in user who has never set a display name, **When** they view their own identity, **Then** the interface falls back to their email (or initials derived from it) rather than showing something broken or blank.

---

### User Story 3 - A consistent, finished-looking interface (Priority: P3)

Across every screen the product already has (and every one this feature adds), spacing, typography, buttons, cards, menus, forms, modals, empty states and error states look like they belong to one deliberate design, at the desktop resolutions the product targets, with no visibly broken or overlapping elements.

**Why this priority**: Real and repeatedly raised, but it is a quality bar applied on top of P1/P2's functional work — polishing a screen that doesn't exist yet is wasted effort, so this closes out after the screens exist.

**Independent Test**: Can be fully tested by an inventory pass over every screen in the app at the product's supported desktop widths, checklist-style, confirming each screen matches the single design system this feature defines or extends, with zero visibly broken layouts.

**Acceptance Scenarios**:

1. **Given** the design tokens introduced mid-session (colors, type, spacing, radius), **When** this feature's audit runs, **Then** a decision is recorded on whether that system is extended as-is or revised, and every screen — old and new — is confirmed to use it (no screen still reading its own one-off styling).
2. **Given** a documented minimum design system (layout, sidebar, header, breadcrumbs, cards, tables, forms, buttons, modals, loading/empty/error states), **When** any screen in the product is inspected, **Then** it visibly follows that system rather than improvising its own.
3. **Given** the product's supported desktop widths, **When** any screen is resized within that range, **Then** no element overlaps, overflows its container, or becomes unreachable.

---

### Edge Cases

- What happens when a user has a real ProjectMembership but the project has zero Boards/Tasks/Files yet? Each new screen must show a real, on-brand empty state (per US3) that invites the first action, not a blank page.
- How does the interface distinguish "you don't have access to this" from "this doesn't exist yet"? These are two different denials (RBAC vs. roadmap) and must never look identical to the user.
- What happens if a user's display name or avatar is absent (the common case, since no prior user ever set one)? Must degrade to email/initials, never to a broken image or empty box.
- What happens when an account-settings password change is submitted with the current password wrong? Must fail with a clear, specific message, distinct from any other account-settings error.
- What happens to a signed-in user's open session on another device when they change their password? Existing sessions must not be silently and invisibly killed without the same session-management visibility feature 002 already gives (`/auth/sessions`).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST audit every project-navigation item against what actually exists in both backend and frontend, and produce a corrected mapping before any UI changes are made, so the fix is driven by evidence rather than another guess.
- **FR-002**: The system MUST mark a navigation item as available only when a real screen exists for it AND that screen is backed by a real, RBAC-checked endpoint — matching the standard already established by this session's Members fix.
- **FR-003**: The system MUST provide a Boards screen (list of a project's boards, opening a board's columns) reachable from navigation, using the existing boards/tasks backend (spec 007).
- **FR-004**: The system MUST provide a Tasks view (at minimum, task movement and detail within a Board, per spec 007's existing capability) reachable from navigation.
- **FR-005**: The system MUST reclassify Integrations as available and reachable from navigation, reusing the existing `ConnectionPanel`, `RepositoryLinkSelector`, and `IssueDraftReview` components without rebuilding them.
- **FR-006**: The system MUST provide a Files screen (upload, list, download, delete within a project) reachable from navigation, using the existing files backend (spec 008).
- **FR-007**: The system MUST retire the separate `AI` navigation item and reconcile it with `Runs` (spec 012's agent catalog/start-run/timeline screen), which becomes the single project-facing AI surface — no new, separate AI-usage screen is built.
- **FR-008**: The system MUST provide a Settings hub, reachable from navigation, covering two scopes from one place: (a) personal account — email, an in-session password change (current + new password, independent of the forgot-password email flow), display name, and avatar; (b) project/workspace administration — rename a project, rename a workspace, and archive a workspace, all reusing existing endpoints (project rename and workspace rename/archive were already implemented in feature 004/003 — corrected during Phase 4 implementation after an initial research error assumed project rename needed a new endpoint; see research.md).
- **FR-009**: The system MUST expose the signed-in user's identity (display name if set, else email; avatar if uploaded, else initials derived from the display name or email) in the application header, adjacent to sign-out, linking to the Settings hub from FR-008.
- **FR-009a**: The system MUST let a signed-in user upload, replace, and remove their own avatar, reusing the existing Files/storage upload-validate-store pattern (spec 008, S3-compatible adapter) scoped to the user's account rather than a project.
- **FR-010**: The system MUST NOT mark any navigation item as available unless FR-002 is satisfied for it — including re-auditing every item already marked available before this feature (Overview, Brainstorm, Ideas, Runs, Members) to confirm none of them regressed to a stale claim.
- **FR-011**: The system MUST define or confirm a single design-token system (color, typography, spacing, radius, shadow) and apply it to every screen this feature touches or adds — no screen may introduce its own one-off values.
- **FR-012**: The system MUST document a minimum design system covering: page layout, sidebar, header, breadcrumbs/context indicator, cards, tables, forms, buttons, modals, loading state, empty state, and error state — so future features have one pattern to follow instead of improvising per screen.
- **FR-013**: The system MUST remain usable and free of visibly broken layout (overlap, overflow, unreachable controls) across the desktop widths the product already supports (per feature 005's responsive baseline).
- **FR-014**: The system MUST distinguish, in its interface copy and visual treatment, between "not available to you" (RBAC denial) and "not built yet" (roadmap) — these must never render identically.
- **FR-015**: The system MUST produce a written inventory of any capability documented in the product's architecture or prior specs that still has no reachable frontend surface after this feature ships, so remaining gaps are explicit rather than silently deferred again.

### Key Entities

- **UserProfile** (extends the existing `User` entity from feature 002): adds a display name and an avatar reference into the existing Files/storage system (FR-009a). Does not replace or duplicate `User`; it is the account-facing projection of it.
- **NavigationAudit**: not a persisted entity — the point-in-time record (produced by FR-001) mapping each navigation item to its actual backend/frontend state, used to drive FR-002's corrections and FR-015's gap inventory.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can create and manage a project end-to-end — idea, board, task, file, AI assist, and a teammate invited via Members — without leaving the workspace for any capability the product claims to offer.
- **SC-002**: Zero navigation items render a blank or broken screen when clicked; every item is either a working screen or a clearly labeled unavailable state.
- **SC-003**: 100% of screens in the product (audited screen-by-screen) visibly use the single documented design system — no screen identifiably uses different spacing, type, or color conventions than the rest.
- **SC-004**: No layout defect (overlap, overflow, unreachable control) is observable across the product's supported desktop widths during the full-screen inventory pass.
- **SC-005**: A signed-in user can identify who they're logged in as and change their password without contacting support or using the forgot-password email flow.

## Assumptions

- Mobile app parity is out of scope for this feature — it targets the web app's desktop workspace specifically, matching where the complaint was raised.
- "Principais resoluções desktop" is read as the same desktop breakpoint range feature 005 already established (this feature does not introduce new breakpoints, only fixes violations of the existing ones).
- Boards/Tasks/Files web screens reuse existing backend contracts as-is (specs 007, 008); this feature does not change those APIs, only builds the missing frontend against them.
- Existing session-management visibility (`/auth/sessions`, feature 002) is reused for any session implication of a password change (Edge Cases) rather than building new session UI.
- Avatar uploads reuse spec 008's existing upload-URL/validation/storage pattern rather than introducing a second storage path; only the ownership scope (user vs. project) differs.
- Project rename turned out to already exist (feature 004) — every FR-008 requirement reuses an existing endpoint; the only genuinely new backend surface in this feature is the account/avatar/password work under FR-008/FR-009.

## Clarifications

### Session 2026-08-15

- Q: Should the new "AI" navigation item be a distinct screen, or should it be reconciled with the existing "Runs" screen (spec 012's AgentsPage — agent catalog, start run, run timeline), which already covers agent/AI usage inside a project? → A: Reconcile — "AI" is retired as a separate nav item; "Runs" is the one project-facing AI surface (renamed if needed to reflect both). No new AI-usage screen is built.
- Q: Should the account avatar be a real uploaded image (reusing the Files/storage backend from spec 008) or a generated placeholder (e.g. initials on a color), given no avatar field or storage path exists today? → A: Real upload, reusing the existing Files/storage backend (spec 008, `RustFS` via the S3-compatible adapter) — same upload/validation pattern as project file attachments, scoped to the user's own account instead of a project.
- Q: Does "Configurações" mean personal account settings only, or should this feature also expose project/workspace-level settings under the same nav item? → A: Both — Settings is a hub covering personal account (email, password, display name, avatar) and project/workspace administration (rename project, rename/archive workspace) reachable from the same place, reusing existing workspace rename/archive endpoints (feature 003) and adding the one that's missing (project rename).
