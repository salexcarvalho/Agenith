# Git / Branch Strategy

## Branches

- `main`: releasable history; production deployments come from version tags.
- `develop`: integration branch for staging.
- `release/<version>`: release candidate/homologation stabilization.
- `feature/<spec>-<slug>`: feature development.
- `fix/<slug>`: non-release hotfix/fix work.

## Pull requests

- no direct feature commits to `main`;
- link PR to active spec/tasks;
- CI + review required;
- architecture changes require ADR;
- sensitive changes require security review.

## Production

Prefer immutable image tags such as `agenith-api:1.0.0` and `agenith-web:1.0.0` produced from an approved tag on `main`.
