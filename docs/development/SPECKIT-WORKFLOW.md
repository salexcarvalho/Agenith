# SpecKit + Claude Code Workflow

## Purpose

Agenith development follows GitHub Spec Kit. Claude Code is the primary coding-agent integration for the project.

## Bootstrap

```bash
uv tool install specify-cli
./scripts/bootstrap-speckit.sh
claude
```

The bootstrap script initializes SpecKit in the current repository with the Claude integration and restores the approved Agenith Constitution if the init process replaces it.

## Feature flow

```text
/speckit.specify
/speckit.clarify
/speckit.plan
/speckit.checklist   # when useful
/speckit.tasks
/speckit.analyze
# human reviews the artifacts
/speckit.implement  # only after approval to implement
/speckit.converge   # when validating completion/gaps
```

## Important distinction

The product Agenith will integrate with SpecKit concepts and may prepare/export specs/context. The initial product does not execute the developer's Claude Code environment. The developer chooses when to run `/speckit.tasks` and implementation externally.

## Feature sizing rule

Avoid a single specification called “build Agenith”. Features must be bounded enough to review and validate independently.

Initial sequence is in `specs/SPEC-BACKLOG.md`.
