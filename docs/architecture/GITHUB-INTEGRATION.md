# GitHub Integration

## Initial source of truth

Agenith Task is authoritative. GitHub Issue is an external representation/target.

## First capabilities

- OAuth/app/token connection strategy (to be specified);
- choose accessible repositories;
- link Project to one or more repositories;
- draft issue content from a human-selected Task/Idea/spec context;
- AI may improve issue wording;
- human confirms creation under approval policy;
- create issue;
- store external ID/number/URL/repository;
- show sync/last-action state;
- retry idempotently after recoverable failures.

## Not in initial synchronization

- arbitrary inbound overwrites of Agenith Task;
- automatic task creation from GitHub issues;
- PR merge automation;
- autonomous code changes.

## Future adapters

Use `EngineeringTrackerPort` so Azure DevOps/Jira/GitLab can be introduced without altering task domain semantics.
