---
name: prepare-feature
description: Prepare one Agenith backlog feature through SpecKit Specify, Clarify, Plan, Checklist, Tasks, and Analyze, then stop at the mandatory human-review gate. Use from feature 002 onward.
argument-hint: "[NNN|NNN-feature-slug]"
disable-model-invocation: true
---

# Prepare Agenith Feature

Prepare the Agenith feature identified by `$ARGUMENTS` from its backlog brief through the complete pre-implementation SpecKit flow.

This skill is **preparation and inspection only**.

## Hard stop

You MUST NOT:

- run `/speckit.implement`;
- run `/speckit.taskstoissues`;
- implement application code;
- create migrations;
- change Compose/runtime infrastructure;
- commit;
- push;
- open GitHub issues or pull requests;
- perform external write actions.

The workflow ends at **human review**.

## 1. Resolve the backlog brief

The input is `$ARGUMENTS`.

Accepted examples:

- `002`
- `002-identity-authentication`

If only a numeric prefix is provided, find exactly one matching file:

`specs/backlog/<NNN>-*.md`

If no match or more than one match exists, stop and report the ambiguity.

Do **not** move, rename, or delete the backlog brief. It remains the planning source.

## 2. Preflight

Before invoking SpecKit, read the minimum authoritative context:

1. `CLAUDE.md`
2. `.specify/memory/constitution.md`
3. `docs/product/PRD.md`
4. `docs/development/SPECKIT-FEATURE-WORKFLOW.md`
5. the selected backlog brief
6. relevant ADRs under `docs/adr/`
7. relevant completed feature artifacts under `specs/`
8. relevant architecture/security documents only when required

Confirm that required predecessor features are complete enough for this feature to be specified safely.

If an unresolved predecessor decision blocks the feature, stop and ask the human.

## 3. Use the installed SpecKit integration

Use the project's installed SpecKit command/skill implementation.

Preferred command sequence:

1. `/speckit.specify`
2. `/speckit.clarify`
3. `/speckit.plan`
4. `/speckit.checklist`
5. `/speckit.tasks`
6. `/speckit.analyze`

If this installation exposes SpecKit as agent skills instead of slash commands, invoke the matching installed `speckit-*` skills.

Do not reproduce SpecKit manually when the installed integration is available.

## 4. Specify

Invoke the SpecKit specification step using the selected backlog brief as the feature input.

Specification rules:

- describe **what** must be delivered and **why**;
- preserve the PRD and Constitution;
- use approved previous decisions;
- do not introduce a different product direction;
- do not invent autonomous task creation or autonomous software development behavior;
- avoid implementation detail unless it is already a binding project constraint;
- keep requirements testable.

After Specify, verify that the active feature corresponds to the requested backlog item.

## 5. Clarify loop

Invoke the SpecKit clarification step.

For each ambiguity, classify it as either:

### A. Already decided

You may resolve it without interrupting the human only when the answer is explicit in one or more authoritative sources:

- PRD;
- Constitution;
- approved ADR;
- approved prior spec;
- documented architecture/security policy;
- explicit backlog requirement.

Cite the source internally in the resulting artifact when useful.

### B. New decision required

Stop and ask the human when the answer would create or materially change:

- product behavior;
- business rules;
- authentication or authorization;
- RBAC;
- tenant/project isolation;
- privacy;
- security;
- data retention;
- major data model behavior;
- infrastructure topology;
- external side effects;
- provider strategy;
- a new architectural dependency;
- an ADR-worthy decision.

When stopping, provide:

1. the question;
2. why it matters;
3. viable options;
4. your recommended option and trade-off.

Do not guess.

After the human answers, incorporate the answer and continue the clarification loop until no material ambiguity remains.

## 6. Plan

Invoke the SpecKit planning step.

Use the already-approved Agenith technical baseline automatically where relevant:

- modular monolith;
- Python/FastAPI backend;
- React/TypeScript Web;
- React Native + Expo mobile;
- PostgreSQL system of record;
- Redis for non-authoritative ephemeral/async concerns;
- RustFS through an S3-compatible storage port/adapter;
- Docker Compose environments;
- API-first;
- external providers behind ports/adapters;
- i18n `pt-BR` and `en-US`;
- light/dark theme;
- auditability;
- human-in-the-loop;
- project-scoped memory isolation.

Allow SpecKit to generate the appropriate design artifacts, including when applicable:

- `plan.md`;
- `research.md`;
- `data-model.md`;
- `contracts/`;
- `quickstart.md`;
- security/testing strategy;
- architecture diagrams.

If the plan requires changing an approved architecture decision, stop and request human approval before creating or changing an ADR.

## 7. Checklist

Invoke `/speckit.checklist` or the equivalent installed skill.

Treat checklist failures as defects in the source artifacts.

Do not merely mark a failed requirement as accepted.

Fix the correct source artifact, then rerun the relevant validation.

## 8. Tasks

Invoke `/speckit.tasks` or the equivalent installed skill.

Tasks must:

- derive from the approved spec and plan;
- have clear ordering/dependencies;
- be implementation-sized and reviewable;
- include tests;
- include security/RBAC/i18n concerns where applicable;
- include API/data/frontend/mobile/infra/documentation work only when in scope;
- avoid adding new requirements;
- mark safe parallelism only where dependencies genuinely allow it.

Task generation here is a **developer-controlled SpecKit activity**. It does not change the Agenith product rule that product AI does not autonomously create project tasks.

## 9. Analyze loop

Invoke `/speckit.analyze` or the equivalent installed skill.

Check consistency across at least:

`spec.md ↔ plan.md ↔ research/data-model/contracts ↔ tasks.md`

Resolve:

- CRITICAL findings;
- HIGH findings;
- missing task coverage;
- tasks with no requirement basis;
- contradictions;
- duplicate requirements;
- Constitution violations;
- missing security/RBAC tests;
- missing tenant isolation controls;
- missing i18n implications;
- undocumented architecture drift.

For a fix:

- correct the source artifact;
- regenerate dependent artifacts when necessary;
- rerun Analyze.

If fixing a finding requires a new human decision, stop and ask.

Do not downgrade a finding merely to reach a clean result.

## 10. Human-review gate

When the pre-implementation artifacts are consistent, STOP.

Return a concise review packet with:

### Feature
Number and name.

### Specification
What will be delivered.

### Clarifications
Decisions applied, including human decisions made during this run.

### Plan
Key technical approach.

### Data model
Created/changed entities and persistence implications.

### Contracts
Created/changed APIs or external contracts.

### Tasks
Task count and major groups.

### Security / RBAC / tenancy
Relevant controls.

### Risks
Outstanding technical or product risks.

### Analyze
Final CRITICAL/HIGH counts and important remaining MEDIUM/LOW findings.

### Files changed
List only preparation/specification artifacts changed by this workflow.

End with exactly:

**STATUS: READY FOR HUMAN REVIEW**

Do not implement until the human explicitly approves implementation.
