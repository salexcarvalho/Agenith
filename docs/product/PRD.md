# PRD — Agenith

**Version:** 0.1 foundation  
**Status:** approved baseline for specification-driven development

## 1. Product vision

Agenith is a self-hosted workspace that helps people and teams turn ideas into structured, trackable project work without losing context across multiple projects. It combines brainstorming, idea validation, project boards, tasks, documentation, GitHub integration and assistive AI in a single product.

The differentiator is not autonomous execution. The differentiator is **context preservation + structured human decision-making + AI assistance + traceable approvals**.

## 2. Problem

People working on several parallel initiatives lose information across chat conversations, notes, boards, issue trackers, documents and AI sessions. Ideas are often detached from decisions and later from the tasks created to implement them. AI can improve planning and writing, but unmanaged autonomy creates trust, cost and governance problems.

Agenith must centralize this flow while keeping the human responsible for project decisions.

## 3. Target users

- individual software/product builders managing multiple projects;
- small/medium product and engineering teams;
- open-source maintainers;
- technical managers who use GitHub and AI-assisted development;
- organizations that prefer self-hosted infrastructure.

## 4. Product principles

1. Human in control.
2. Context belongs to the project.
3. AI assists decisions; it does not replace them.
4. Self-hosting should be simple.
5. Integrations are adapters, not domain dependencies.
6. Every meaningful external/AI action is traceable.
7. Internationalization and accessibility are baseline requirements.
8. Specifications precede implementation.

## 5. Tenancy and navigation

```text
Organization
  └── Workspace
       ├── Project A
       ├── Project B
       └── Project C
```

A user may belong to multiple projects and workspaces. The home experience must aggregate projects and assigned work without leaking unauthorized project context.

### Project navigation

- Overview
- Brainstorm
- Ideas
- Boards
- Tasks
- AI / Assistance
- Runs / Activity
- Members
- Integrations
- Files
- Settings

## 6. Authentication and account

Required:
- email/password sign-up or admin-created user;
- email verification;
- forgot/reset password;
- session management;
- logout current/all sessions;
- account language/theme preferences;
- foundation for GitHub OAuth and future OIDC/SAML.

GitHub OAuth can be implemented with the GitHub integration phase; it is not a prerequisite for the first authentication slice.

## 7. RBAC and membership

### Organization roles
- OWNER
- ADMIN
- MEMBER

### Workspace roles
- OWNER
- ADMIN
- MEMBER
- VIEWER

### Project roles
- PROJECT_MANAGER
- EDITOR
- MEMBER
- VIEWER
- APPROVER (capability that may be assigned through policy/role)

A user must be a ProjectMember to access a project. A ProjectMember implies a valid Workspace association. If an accepted project invitation targets a person not yet in the workspace, Agenith creates the minimum workspace membership required by policy.

Any project member with invite permission may propose an invitation. The invitation only becomes effective after Project Manager approval.

## 8. Project privacy

Initial visibility values:
- `PRIVATE`: only explicit project members.
- `WORKSPACE`: discoverable/visible according to workspace policy; actions still follow project permissions.

`PUBLIC` is reserved for a later release.

## 9. Brainstorm

The Web application provides a simplified spatial canvas inspired by digital whiteboards, without attempting to reproduce a full design tool.

Nodes/cards support:
- position and dimensions;
- title/description;
- type/category;
- tags;
- links/edges;
- comments;
- author and timestamps;
- conversion/reference to Idea;
- AI validation request;
- approval/decision history.

Mobile shows and edits simplified brainstorm content; full freeform canvas interactions remain Web-first.

## 10. Ideas

Ideas are distinct from Tasks.

Lifecycle baseline:
`DRAFT -> PROPOSED -> IN_REVIEW -> APPROVED -> PLANNED -> IN_EXECUTION -> DONE`

Alternate terminal states:
`REJECTED`, `ARCHIVED`.

AI may:
- validate clarity;
- identify missing information;
- identify contradictions and risks;
- suggest better title/description;
- ask useful questions;
- help prepare a decision record;
- help prepare a SpecKit-ready description.

AI may **not** silently create a task set from the idea.

## 11. Boards

A Project can own multiple Boards. Each board owns ordered columns and cards/tasks.

Default board template:
- Backlog
- To Do
- In Progress
- Review
- Done

Columns are customizable and may later support WIP limits.

## 12. Tasks

Initial task model:
- title;
- rich description;
- project;
- board/column placement;
- status;
- priority;
- assignee(s);
- reporter;
- labels;
- due date;
- checklist;
- attachments;
- comments;
- dependencies;
- links to Idea/Spec/GitHub;
- activity history.

The domain must be evolvable to Epic/Story/Feature/Bug/Subtask without redesigning authorization or integrations.

AI may suggest task titles, descriptions, acceptance ideas, technical notes and GitHub issue wording. The human decides whether to create/update the task.

## 13. Agents and skills

Agents are official product capabilities maintained by the Agenith codebase. End users do not create arbitrary agents in the UI. Contributors may propose new or modified agents/skills through the repository contribution workflow.

Initial built-in agents:
- Agenith Orchestrator
- Idea Analyst
- Product Analyst
- Project Planner
- Solution Architect
- Specification Reviewer
- Task Writing Assistant
- GitHub Assistant
- Quality Reviewer
- Security Reviewer
- Documentation Agent

The Orchestrator may route validation/planning requests to specialized agents but does not gain permissions beyond the requesting context.

Skills are reusable, versioned capabilities assigned to agents and governed by risk/approval policy.

## 14. Approval engine

Autonomy levels:
- `READ_ONLY`
- `AUTO`
- `SUPERVISED`
- `HUMAN_REQUIRED`

Action risk classes:
- READ
- GENERATE
- INTERNAL_WRITE
- EXTERNAL_WRITE
- DESTRUCTIVE
- SECURITY_SENSITIVE

The data model supports N approvals; the first product version requires one qualified human approval unless a policy explicitly says otherwise.

## 15. Agent Runs

Every meaningful AI/agent workflow creates an AgentRun containing steps, artifacts, tool/provider usage, cost estimation, approvals and result status.

Users can inspect:
- what was requested;
- which agent/skill/model ran;
- what context was used at a high level;
- what artifacts were generated;
- whether approval was required;
- token/cost estimates;
- final outcome.

## 16. Memory

Memory scopes:
- session;
- project;
- workspace-approved shared context;
- agent operational memory.

Project memory is isolated by default. Cross-project retrieval requires explicit authorization and must be logged.

## 17. AI Gateway

Supported provider architecture from the beginning:
- OpenAI
- Anthropic
- Google Gemini
- NVIDIA
- extensible provider interface for future providers/local models.

BYOK:
- global administrator credentials;
- optional workspace overrides when permitted;
- encrypted secret storage;
- secrets never returned to clients after creation.

Model catalog:
- administrator registers/enables concrete provider model IDs;
- user chooses only from the allowed catalog;
- agents may restrict eligible model capabilities/policies further.

Usage telemetry:
- provider;
- model;
- input/output tokens where reported;
- latency;
- estimated cost;
- organization/workspace/project;
- user;
- agent/skill/run.

## 18. SpecKit integration

SpecKit is both:
1. the development methodology used to build Agenith; and
2. a product integration that can prepare/export project context into SpecKit-compatible artifacts/workflows.

The Web Agenith product does not execute Claude Code in the initial release. It can prepare/validate specifications and export artifacts. `/speckit.tasks` and implementation execution are initiated by the developer in their own development environment.

## 19. GitHub integration

First external engineering integration.

Capabilities target:
- connect GitHub account/organization/repository;
- link Project to repository/repositories;
- prepare issue title/body using AI assistance;
- create GitHub Issue only after user action/approval policy;
- store external ID/URL/status/sync metadata;
- display integration status;
- later add inbound synchronization and PR/deployment context.

Initial source of truth: Agenith Task. GitHub Issue is integration target.

Future adapters: Azure DevOps, Jira, GitLab.

## 20. Files and object storage

Use `StoragePort` + S3-compatible adapter. Default self-hosted implementation is RustFS. Domain/application code never imports RustFS-specific concepts.

Initial object types:
- attachments;
- avatars;
- brainstorm images;
- documents;
- agent/run artifacts.

## 21. Notifications

Channels:
- in-app;
- email/SMTP;
- push mobile.

Notification routing is abstracted through `NotificationPort`. Initial push architecture assumes Apprise as notification adapter with FCM as mobile delivery path, subject to implementation validation.

## 22. Mobile

React Native + Expo.

Initial scope:
- authentication;
- organization/workspace/project navigation;
- project overview;
- ideas;
- tasks;
- boards/card movement;
- comments;
- approvals;
- AI assistance;
- notifications/push;
- activity/runs summaries.

Full spatial brainstorm canvas is not a first mobile requirement.

## 23. Internationalization

Supported from first implementation:
- `en-US`
- `pt-BR`

Internal identifiers and API error codes use English. User-facing strings are localization keys. Emails, notifications and agent-facing templates that appear to users must be localizable.

## 24. UX

Design language: clean, dense when appropriate, keyboard-friendly and modern. Conceptual references: Linear/Notion/Miro patterns without cloning.

Must include:
- responsive layout;
- persistent project/workspace context;
- command/search entry;
- light/dark/system theme;
- accessible contrast and focus;
- empty/loading/error states;
- clear approval indicators;
- clear AI-generated/suggested content labeling.

## 25. Deployment

Self-hosted via Docker Compose with separate configuration for:
- development
- staging
- homologation
- production

Production goal: clone/release package + environment configuration + one Compose command; no source-code edits required.

## 26. Observability

Core:
- structured logs;
- health/readiness endpoints;
- metrics endpoint;
- correlation/request IDs;
- audit logs.

Optional profile:
- OpenTelemetry Collector;
- Prometheus;
- Grafana;
- Loki/Tempo or equivalent.

## 27. Security baseline

- password hashing using a modern memory-hard algorithm;
- short-lived access/session strategy with secure refresh/session handling;
- CSRF protection when cookie-based flows require it;
- rate limiting for authentication and sensitive actions;
- encrypted provider secrets;
- tenant/project authorization enforced server-side;
- signed/expiring object download URLs where applicable;
- immutable/auditable approval and external action records;
- secure headers and CORS allowlists;
- dependency and secret scanning in CI.

## 28. Out of scope for the first complete release

- autonomous code execution or hosted Claude Code runner;
- arbitrary user-authored executable agents;
- public project publishing;
- full bidirectional GitHub conflict resolution;
- billing/SaaS subscription engine;
- mandatory Kubernetes;
- full Miro-equivalent mobile canvas.

## 29. Success criteria

A self-hosted user should be able to:
1. install Agenith via documented Docker Compose flow;
2. create account/organization/workspace/project;
3. invite and approve project collaborators;
4. capture and validate an idea;
5. organize multiple boards and tasks;
6. use an administrator-approved AI model to improve/validate work;
7. inspect AI usage/cost and Agent Runs;
8. approve sensitive agent actions;
9. connect a GitHub repository and create a reviewed issue;
10. use Web and Mobile with English or Portuguese interface;
11. preserve project memory without leaking context across projects.
