# Agenith Constitution

**Version:** 1.0.0-foundation  
**Ratified:** 2026-08-13

## I. Spec-Driven Development is mandatory

Every non-trivial feature MUST have current specification, clarification when needed, technical plan and actionable tasks before implementation. SpecKit artifacts are first-class project records, not disposable prompts.

## II. Humans own project decisions

AI may analyze, validate, suggest, rewrite and prepare drafts. It MUST NOT silently create project tasks, execute software development, publish external changes, or override human decisions. Actions with external, destructive or security-sensitive side effects MUST obey the approval engine.

## III. Human-in-the-loop is a domain primitive

Approval level, action risk, approver identity, decision, timestamp and resulting side effect MUST be auditable. The system MUST support `READ_ONLY`, `AUTO`, `SUPERVISED` and `HUMAN_REQUIRED` policies.

## IV. Tenant and project isolation

Authorization MUST be enforced server-side for Organization, Workspace and Project resources. Project memory and private context MUST NOT cross project boundaries without explicit authorization and audit.

## V. API-first architecture

Web and Mobile MUST use the same supported backend API contracts. Business rules MUST NOT live only in a UI client.

## VI. Modular monolith before microservices

The first architecture is a well-bounded modular monolith plus workers/adapters. Service extraction requires a concrete scalability, ownership, security or reliability reason and an ADR.

## VII. Domain rules do not depend on vendors

AI, storage, notification and engineering-tool providers MUST be behind ports/adapters. Domain/application modules MUST NOT import RustFS, GitHub, OpenAI, Anthropic, NVIDIA, Gemini or notification-provider-specific SDK semantics directly.

## VIII. Administrator-governed AI

Administrators define provider credentials and the enabled model catalog. Users may choose only allowed models. Agent policies may further restrict models. AI usage MUST capture provider/model/usage/latency/cost estimates when available.

## IX. Agents and skills are controlled capabilities

Built-in product agents and skills are versioned with Agenith. End users do not upload arbitrary executable agents/skills in the first release. Community changes enter through repository review.

## X. Data changes are migration-first

Persistent schema changes MUST use versioned migrations. PostgreSQL is the system of record. Redis and object storage MUST NOT become hidden relational sources of truth.

## XI. Security by default

Secrets MUST never be committed or returned to clients after creation. Authentication, authorization, secure password storage, rate limiting, secure headers, CORS policy, object access controls and audit requirements are part of Definition of Done for affected features.

## XII. Auditability and traceability

Sensitive mutations, approval decisions, AI runs and external integration actions MUST be traceable through stable identifiers and timestamps. Logs MUST avoid plaintext secrets and unnecessary sensitive content.

## XIII. Internationalization from first UI implementation

No user-facing application string should be hardcoded when it belongs in the localization layer. `en-US` and `pt-BR` are required baseline locales. Internal identifiers/error codes remain stable and language-neutral/English.

## XIV. Accessible light/dark UI

Web and Mobile MUST support light/dark/system theme behavior where the platform permits. Keyboard/focus behavior, contrast, loading/empty/error states and accessible labels are baseline requirements.

## XV. Docker-first self-hosting

The production goal is deployment by environment configuration and Docker Compose without editing application source. Development, staging, homologation and production MUST have separate data/secrets/configuration boundaries.

## XVI. Quality gates precede completion

A change is not complete until relevant automated tests, type/lint checks, RBAC negative-path tests, documentation/spec updates and security review gates pass. Tests MUST verify denied behavior, not only happy paths.

## XVII. Backward-compatible public contracts

Breaking API, event or integration contract changes require explicit versioning/migration strategy and an ADR when impact is significant.

## XVIII. Source-of-truth is explicit

For the initial GitHub integration, Agenith Task is the source of truth and GitHub Issue is an integration target. Bidirectional conflict resolution requires a separate approved design.

## XIX. Storage is S3-compatible by contract

The default self-hosted storage is RustFS, but application code MUST depend on an S3-compatible storage port/adapter contract rather than RustFS-specific APIs.

## XX. Documentation evolves with the system

PRD, ADRs, architecture docs and active SpecKit artifacts MUST be updated in the same change that changes the corresponding product or architecture decision.

## Governance

- Constitution changes require explicit human review.
- A change that conflicts with a principle MUST either be redesigned or propose a Constitution amendment with rationale.
- ADRs may refine implementation choices but may not silently override the Constitution.
- Security and human-approval principles receive highest precedence when tradeoffs exist.
