# Feature Backlog Briefs

These files are **planning briefs**, not active SpecKit feature directories.

Only the feature currently being worked on should be materialized by SpecKit under `specs/<NNN-feature-name>/`. Keeping future work here avoids interfering with SpecKit feature numbering/branch management while preserving enough context to start each `/speckit.specify`.

Workflow for each brief:

1. Review the brief and completed dependencies.
2. Run the prompt under **SpecKit seed prompt** in Claude Code.
3. After human review, run `/speckit.specify`.
4. Continue with clarify → plan → checklist (when useful) → tasks → analyze.
5. Human approves before `/speckit.implement`.

