# Agenith — AI Repository Hygiene Policy

## Principle

Version control must contain the **reproducible project process**, not every transient conversation or working prompt used during development.

## Version in Git

Keep these shared, project-authoritative artifacts tracked:

- `CLAUDE.md`
- `AGENTS.md`
- `.claude/agents/**`
- `.claude/skills/**`
- `.claude/settings.json` when it contains shared project policy
- `.specify/memory/constitution.md`
- project-specific SpecKit templates/overrides
- `specs/backlog/**`
- active/completed `specs/<feature>/**`
- PRD, architecture docs, ADRs, security docs
- source code, migrations, tests, CI/CD and deployment manifests
- intentionally curated public examples under `docs/examples/`

Generated SpecKit design artifacts such as `spec.md`, `plan.md`, `tasks.md`, `data-model.md`, `contracts/`, checklists and research are part of the project's engineering record and should normally be versioned.

## Keep local / ignored

Do not version transient or machine-specific material:

- `.claude/settings.local.json`
- `CLAUDE.local.md`
- `.specify/feature.json`
- `.specify/extensions/*/local-config.yml`
- ad-hoc working prompts
- scratch notes
- local experiments
- local environment files and secrets
- runtime/local storage data

## Prompts policy

The root `prompts/` directory is considered **local working material**.

Only `prompts/README.md` is tracked.

When a prompt becomes a stable, reusable project workflow, convert it into one of:

- `.claude/skills/<name>/SKILL.md`
- `.claude/agents/<name>.md`
- a SpecKit template/override
- permanent project documentation

When a prompt is worth publishing for education/transparency, copy a sanitized, curated version to:

```text
docs/examples/prompts/
```

Do not publish raw prompt history by default.

## Security

Never put API keys, access tokens, passwords, private customer/project data, or sensitive local paths into committed prompts or AI configuration.

If a sensitive value was already committed, deleting the file in a later commit does not remove it from Git history. Rotate the secret and remediate repository history as required.
