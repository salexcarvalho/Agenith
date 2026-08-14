---
name: prepare-feature
description: Prepare one Agenith feature through SpecKit Specify, Clarify, Plan, Checklist, Tasks and Analyze. Dependency readiness is based on design, not predecessor implementation.
argument-hint: "[NNN|NNN-feature-slug]"
disable-model-invocation: true
---

# Agenith — Prepare One Feature

Input: `$ARGUMENTS`

Never implement, commit, push, deploy or create external issues/PRs.

Resolve the matching backlog brief and read:

- Constitution
- PRD
- `specs/FEATURE-DEPENDENCIES.yaml`
- relevant ADRs
- relevant predecessor design artifacts

Feature numbering is roadmap order, not dependency order.

A **design dependency** does not require implementation. Continue when upstream design artifacts are sufficient; if upstream final human review is pending, mark the dependency provisional and report revalidation risk.

An **implementation dependency** blocks only when there is a concrete documented reason that preparation requires runtime/implemented behavior.

Then run the installed SpecKit equivalents of:

1. Specify
2. Clarify
3. Plan
4. Checklist
5. Tasks
6. Analyze

Clarify from authoritative documentation when possible. Ask the human for new product, security, RBAC, privacy, tenancy, architecture, infrastructure or significant data decisions, then continue after the answer.

Resolve CRITICAL/HIGH Analyze findings where possible.

Stop before implementation and report provisional dependencies/revalidation risks.

End exactly:

**STATUS: READY FOR HUMAN REVIEW**
