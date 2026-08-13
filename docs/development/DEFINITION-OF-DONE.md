# Definition of Done

A feature is complete only when all applicable items are true:

- approved spec and plan exist;
- implementation matches acceptance criteria;
- backend unit/integration tests pass;
- frontend/mobile tests/type checks pass where affected;
- RBAC allowed/denied/isolation paths tested;
- database migration exists for schema change;
- no plaintext secrets introduced;
- audit event coverage exists for sensitive actions;
- i18n keys exist in en-US and pt-BR;
- dark/light UI reviewed where visual UI changed;
- external side effects are retry/idempotency-aware;
- docs/ADR updated when needed;
- security reviewer signs off on sensitive changes;
- SpecKit analyze/convergence reports have no unaddressed blocking findings.
