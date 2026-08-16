# Feature Specification: Product Convergence and Complete User Journeys

**Feature Branch**: `024-product-convergence`

**Created**: 2026-08-16

**Status**: Draft

**Input**: User requested a project-wide audit, rejected the current incomplete experience, and
authorized implementing every confirmed gap in impact order.

## User Scenarios & Testing

### User Story 1 - Manage a project end to end (Priority: P1)

A project member lands on a useful overview and can create and administer boards, columns and
tasks, then open a task to edit its details, checklist, comments and dependencies.

**Independent Test**: Starting from an empty project in the web UI, create a board, column and
task; edit and move the task; add checklist/comment/dependency data; refresh every route and
confirm persisted data and RBAC denials.

**Acceptance Scenarios**:

1. **Given** an empty project, **When** a permitted member opens Overview, **Then** they see real
   project summaries and useful next actions, not a heading-only screen.
2. **Given** a permitted member, **When** they create a board, manage its columns and create a
   task, **Then** every mutation persists through existing spec-007 contracts.
3. **Given** a task, **When** opened, **Then** its editable fields, checklist, comments,
   dependencies, activity and linked integrations are reachable in one detail journey.
4. **Given** insufficient capability, **When** a mutation is attempted, **Then** the server denial
   is presented distinctly from validation, connectivity and empty states.

### User Story 2 - Review decisions and notifications (Priority: P1)

Eligible users can reach approval inbox/policies and notification inbox/preferences from the web
shell, with unread state and project context preserved.

**Independent Test**: Create an approval-triggering action and notification, decide it through the
web UI, inspect the audit outcome and change notification preferences.

### User Story 3 - Use SpecKit and governed AI (Priority: P2)

Members can build/review/export SpecKit context, while authorized administrators can configure AI
providers/models/pricing/overrides and inspect usage. Project users can inspect complete run
timelines.

**Independent Test**: Configure an enabled model, request assistance, explicitly accept/decline,
submit an export for approval, and inspect usage/run history.

### User Story 4 - Complete GitHub workflow (Priority: P2)

Owners can connect GitHub at organization scope; project members can link repositories and review,
edit and submit task/idea issue drafts under the approval policy.

**Independent Test**: Connect, link, draft, edit, approve and create through reachable UI routes
with no plaintext credential exposure.

### User Story 5 - Mobile parity and reliable navigation (Priority: P2)

Mobile screens have complete en-US/pt-BR copy and push deep links resolve real tenancy/board
context without placeholder path segments.

**Independent Test**: Run both locales and themes on simulated device; open idea/task/approval push
links and complete the destination workflow.

### User Story 6 - Evidence-based completion (Priority: P1)

Every prior spec is either accepted with recorded end-to-end evidence or explicitly remains open;
release/backup/observability drills pass before the product is called complete.

**Independent Test**: Every quickstart has a dated result, every task checkbox has evidence, all
quality gates pass, and spec status matches reality.

### Edge Cases

- Empty projects must offer authorized creation actions and helpful read-only states for viewers.
- Archived or revoked tenancy context must fail closed without leaking resource existence.
- Provider/GitHub/network failures must not be mislabeled as RBAC denials.
- Long names, localized copy and dense task content must not overflow at 767px.
- AI suggestions and external actions always retain explicit human acceptance/approval.

## Requirements

### Functional Requirements

- **FR-001**: Every available navigation destination MUST render a real, data-backed journey.
- **FR-002**: Web users with capability MUST create and administer boards, columns and tasks.
- **FR-003**: Web MUST provide complete task detail/edit/checklist/comment/dependency/activity UI.
- **FR-004**: Overview MUST summarize current project work from existing public contracts.
- **FR-005**: Approval and notification components MUST be reachable and contextualized.
- **FR-006**: SpecKit components MUST form one reachable human-approval-first workflow.
- **FR-007**: AI administration MUST be separate from project Runs and capability-gated.
- **FR-008**: Runs MUST expose run selection and timeline/history.
- **FR-009**: GitHub connection, repository linking and issue review/status MUST be reachable at
  their correct organization/project/task scopes.
- **FR-010**: Mobile MUST contain no hardcoded user-facing copy outside localization catalogs.
- **FR-011**: Push deep links MUST resolve real route identifiers before navigation.
- **FR-012**: UI errors MUST distinguish RBAC, validation, conflict, offline and server failures.
- **FR-013**: All new/connected UI MUST support en-US, pt-BR, light/dark and keyboard/focus use.
- **FR-014**: No prior spec may be marked complete without its full quickstart and quality gates.
- **FR-015**: Release, backup and observability drills MUST complete in disposable environments.
- **FR-016**: No external/destructive action or AI suggestion may bypass human approval rules.

## Success Criteria

- **SC-001**: A new project can reach a created, edited and moved task using only the web UI.
- **SC-002**: Zero implemented product components required by specs 010–017 remain unreachable.
- **SC-003**: Zero hardcoded user-facing strings remain in owned mobile application screens.
- **SC-004**: All 23 prior quickstarts have dated pass/fail evidence; failures remain open.
- **SC-005**: API, web and mobile automated suites plus lint/type/build gates pass.

## Assumptions

- Existing API contracts remain the source of truth; new endpoints require a separately recorded
  contract only when composition cannot be achieved safely from existing routes.
- Organization administration gets a distinct route group rather than being mixed into project
  navigation.
- Work proceeds in the priority order authorized by the user; no commit/push is implied.
