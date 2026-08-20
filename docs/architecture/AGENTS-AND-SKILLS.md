# Agents and Skills Architecture

## Two different concepts in this repository

### A. Claude Code development agents
Stored under `.claude/agents/`. They help contributors build Agenith.

### B. Agenith product agents
Declared under `config/agents/` and later persisted/versioned by the application. They are capabilities offered by Agenith to end users.

They are intentionally separate.

## Product Agent Definition

Conceptual fields:
- stable key;
- display localization key;
- purpose;
- allowed skills;
- allowed model capability classes;
- default approval policy;
- memory scope;
- tool/adapter allowlist;
- version;
- enabled flag.

End users do not create arbitrary agents. Community contributions may add/change definitions after code review.

## Initial product agents

### Agenith Orchestrator
Routes requests to appropriate official agent/skill, preserves project scope and collects outputs. It must not escalate permissions.

### Idea Analyst
  - Board-level use (feature 029): analyzes an entire Brainstorm board in one run,
    proposing a per-card triage (Viable / Needs analysis / Not viable) with a written
    justification per card. The proposal is inert until a human applies it; applying is
    an INTERNAL_WRITE gated by the approval engine.
Validates completeness, assumptions, contradictions, risks and useful questions.

### Product Analyst
Improves problem/value/requirements wording and checks user value.

### Project Planner
  - Specification drafting (feature 030): drafts a nine-section Specification from an
    APPROVED Idea (objective through implementation outline) as an Agent Run. The draft
    is human-edited and only becomes the Idea's current Specification through a
    013-gated human approval, which also transitions the Idea to PLANNED.
Helps organize milestones, dependencies and planning narratives without silently creating tasks.

### Solution Architect
Suggests architecture/technical alternatives, tradeoffs and risks.

### Specification Reviewer
Reviews SpecKit-ready specifications for ambiguity, completeness and consistency.

### Task Writing Assistant
  - Task plan generation (feature 031, ADR 0013): proposes a task set from an Idea's
    current Specification. The plan is inert; a human reviews, edits and applies it —
    an INTERNAL_WRITE behind the approval engine — creating real Tasks linked to the
    specification version through task_spec_refs.
Improves a human-created task title/description/acceptance notes. It does not create a task set on its own.

### GitHub Assistant
Prepares/reviews GitHub issue content; publication follows user action/approval policy.

### Quality Reviewer
Checks consistency/quality against project rules.

### Security Reviewer
Flags security/privacy/authorization risks.

### Documentation Agent
Improves architecture/user/developer documentation.

## Skill lifecycle

Official skill source -> code review -> versioned catalog -> release -> enabled/configured by admin/workspace/project policy.

No arbitrary executable skill upload in the first version.
