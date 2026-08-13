## Feature preparation workflow (002+)

- From feature `002` onward, prepare one feature at a time with `/prepare-feature <NNN|slug>`.
- The skill runs SpecKit through Specify → Clarify → Plan → Checklist → Tasks → Analyze.
- It must stop at `STATUS: READY FOR HUMAN REVIEW`.
- Never allow `/prepare-feature` to run implementation, GitHub issue creation, commit or push.
- Backlog briefs remain under `specs/backlog/`; do not move them manually.
- `/speckit.implement` is executed only after explicit human approval.
- After implementation, run `/speckit.converge` before closing the feature.
