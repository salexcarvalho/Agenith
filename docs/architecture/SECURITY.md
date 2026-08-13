# Security Architecture Baseline

## Threat boundaries

- browser/mobile client is untrusted;
- API enforces all authorization;
- external providers are untrusted network dependencies;
- AI output is untrusted content;
- uploaded files are untrusted;
- project context from one tenant/project must not contaminate another.

## Required controls

### Identity
- modern password hashing;
- verified reset tokens with expiration/single use;
- session revocation;
- rate limiting and brute-force protection;
- secure cookie/token transport strategy.

### Authorization
- capability-based RBAC evaluation;
- project membership checks at every protected use case;
- negative-path tests;
- deny by default.

### Secrets
- provider credentials encrypted at rest;
- secret values masked after creation;
- no secrets in logs, URLs, client bundles, repositories or audit payloads.

### AI
- project scope enforced before prompt construction;
- prompt injection treated as untrusted data, especially imported GitHub/content;
- model cannot approve its own sensitive action;
- tools/adapters allowlisted per agent/skill;
- outbound context minimization.

### Storage
- private objects by default;
- authorization before presigned URL generation;
- upload validation and size limits;
- content-disposition controls.

### Web/API
- strict CORS allowlist;
- secure response headers;
- CSRF protection if cookies are used for authenticated mutation;
- request size limits;
- standardized validation errors without stack leakage.

### Supply chain
- lock dependencies;
- dependency scanning;
- secret scanning;
- container scanning before production releases.
