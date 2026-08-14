# Feature Specification: AI Provider & Model Catalog

**Feature Branch**: `010-ai-provider-model-catalog`

**Created**: 2026-08-13

**Status**: Draft

## Clarifications

### Session 2026-08-13

- Q: PRD §17 says AI provider credentials/model catalog are managed by a "global administrator" — but Agenith's RBAC (003/004) is strictly Organization > Workspace > Project scoped, with no platform-wide admin role defined anywhere. Who is authorized to manage this? → A: Organization OWNER, scoped per-Organization — no new platform-wide role invented; each Organization's OWNER(s) manage that Organization's provider credentials/catalog, with Workspace-level override permitted where the Organization allows it. Fits the existing tenancy hierarchy exactly (human-confirmed via AskUserQuestion, a genuinely new RBAC/architecture decision not resolvable from existing sources).

**Input**: User description: "Implement BYOK provider configuration and an administrator-managed
catalog of models users are allowed to choose. Sources: PRD §17 (AI Gateway — provider architecture
for OpenAI/Anthropic/Google Gemini/NVIDIA plus extensible interface; BYOK with global administrator
credentials, optional workspace overrides when permitted, encrypted secret storage, secrets never
returned to clients after creation; model catalog — administrator registers/enables concrete
provider model IDs, user chooses only from allowed catalog, agents may restrict eligible model
capabilities/policies further), Constitution VII (domain rules don't depend on vendors — adapter-
based provider design), VIII (administrator-governed AI), XI (security by default), XII
(auditability). In scope: provider registry for OpenAI/Anthropic/Google/NVIDIA extensibility,
encrypted API credentials, Organization-level configuration plus Workspace override, catalog with
enabled/disabled state, model capabilities metadata, user selects only enabled models, secret
rotation/update flow. Out of scope: AI gateway execution/invocation (011), agent runs (012),
automatic provider discovery as source of truth. Dependencies: 004-rbac-membership-invitations,
008-files-storage (both prepared this session, provisional pending human review). Administrator
scope resolved via AskUserQuestion: Organization OWNER manages that Organization's provider
credentials/catalog; Workspace OWNER/ADMIN may override within limits the Organization allows —
no new platform-wide role is introduced."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization owner configures a provider's credentials (Priority: P1)

An Organization OWNER adds credentials (API key) for a supported provider (OpenAI, Anthropic,
Google Gemini, or NVIDIA) at the Organization level, so the Organization's members can later be
offered models from that provider once the OWNER also enables specific models in the catalog
(Story 2).

**Why this priority**: Nothing else in this feature has meaning without a provider credential
existing — catalog entries and workspace overrides both depend on a configured provider.

**Independent Test**: Can be fully tested by an Organization OWNER submitting a provider's API key,
confirming the provider now shows as configured, and confirming the raw key is never present in any
subsequent read response.

**Acceptance Scenarios**:

1. **Given** an Organization OWNER, **When** they submit a valid-format API key for a supported
   provider, **Then** the credential is stored encrypted and the provider shows as "configured."
2. **Given** a configured provider, **When** any authorized user (including the OWNER who set it)
   retrieves the provider's configuration, **Then** the raw API key value is never included in the
   response — only a masked indicator (e.g., last 4 characters) and configuration metadata.
3. **Given** a configured provider, **When** the Organization OWNER submits a new API key for the
   same provider (rotation), **Then** the old key is replaced and no longer usable, without any
   downtime requirement enforced by this feature (011's gateway execution is out of scope here).
4. **Given** a non-OWNER Organization member, **When** they attempt to configure or view a provider's
   raw credential, **Then** the system denies the action (403 within the Organization context — not
   a non-enumeration case, since the Organization's existence is already known to its own members;
   non-enumeration continues to apply at the Organization-membership boundary itself, per 003).

---

### User Story 2 - Organization owner curates the enabled model catalog (Priority: P1)

An Organization OWNER registers specific model IDs from a configured provider and marks them
enabled or disabled, controlling exactly which models the Organization's users are permitted to
select in any future AI-invocation feature (011+).

**Why this priority**: Equal priority to Story 1 — a configured provider with no enabled models is
inert; the catalog is what actually gates user-facing model choice, which is this feature's core
acceptance baseline ("users cannot invoke unapproved models").

**Independent Test**: Can be fully tested by an Organization OWNER registering a model ID against a
configured provider, enabling it, confirming it appears in the Organization's enabled-model list,
then disabling it and confirming it no longer appears.

**Acceptance Scenarios**:

1. **Given** a configured provider, **When** the Organization OWNER registers a model ID with basic
   capability metadata (e.g., context window, supports-streaming), **Then** the model is added to
   the catalog in a disabled state by default (fail-closed, Constitution VIII/XI).
2. **Given** a catalog entry, **When** the Organization OWNER enables it, **Then** it becomes
   selectable by the Organization's users in any future model-selection UI.
3. **Given** an enabled catalog entry, **When** the Organization OWNER disables it, **Then** it is no
   longer selectable, though this feature does not define behavior for AI invocations already in
   flight (out of scope — that is 011's concern).
4. **Given** a model ID registered against a provider with no stored credential, **When** the OWNER
   attempts to enable it, **Then** the system rejects the action — a model cannot be enabled for a
   provider that has no configured credential.

---

### User Story 3 - Workspace owner applies a permitted override (Priority: P3)

Where the Organization OWNER has explicitly permitted it, a Workspace OWNER/ADMIN narrows (never
widens) the Organization's enabled-model catalog for their specific Workspace — e.g., disabling a
model Organization-wide-enabled model for cost-control reasons within one Workspace.

**Why this priority**: Lowest priority — this is an optional refinement PRD §17 mentions
("optional workspace overrides when permitted"); the feature is fully usable via Organization-level
configuration alone (Stories 1-2) without it.

**Independent Test**: Can be fully tested by an Organization OWNER enabling override permission for
a Workspace, a Workspace OWNER disabling one Organization-enabled model within that Workspace, and
confirming users in that Workspace no longer see it while users in other Workspaces still do.

**Acceptance Scenarios**:

1. **Given** an Organization OWNER has not enabled override permission for a Workspace, **When** a
   Workspace OWNER attempts to change the effective model catalog for their Workspace, **Then** the
   system denies the action.
2. **Given** override permission is enabled for a Workspace, **When** a Workspace OWNER disables an
   Organization-enabled model for that Workspace, **Then** the model becomes unselectable within that
   Workspace only — other Workspaces in the same Organization are unaffected.
3. **Given** an Organization-level model is disabled (Story 2 scenario 3), **When** evaluated
   against any Workspace override, **Then** the Organization-level disablement always wins — a
   Workspace override can only narrow, never widen, the Organization's catalog (this scenario proves
   the "never widen" invariant).

---

### Edge Cases

- What happens when an Organization OWNER disables/removes a provider credential that has enabled
  catalog models depending on it? The system MUST also disable (not delete) those models —
  consistent with User Story 2 scenario 4's fail-closed default; a model can never remain enabled
  against a provider with no credential.
- What happens when an API key is submitted in an invalid format for the target provider? The
  system MUST reject it with a validation error before attempting to store it — no partial/malformed
  credential is ever persisted.
- What happens when a Workspace override references a model that Story 2 later disables at the
  Organization level? The override becomes moot — Organization-level disablement always wins
  (User Story 3 scenario 3); no orphaned override needs separate cleanup since it simply has no
  effect once the underlying model is Organization-disabled.
- What happens to audit visibility for credential rotation? Every configure/rotate/enable/disable
  action MUST be captured in an auditable trail (Constitution XII) recording actor, action, target
  provider/model, and timestamp — but never the credential value itself, consistent with "secrets
  never returned to clients."
- What happens when a Workspace not granted override permission is later granted it, after having
  previously had no override row at all? The Workspace's effective catalog starts identical to the
  Organization's (no narrowing) until the Workspace OWNER/ADMIN actively narrows it — granting
  override permission is not itself a change to the effective catalog.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a provider registry supporting OpenAI, Anthropic, Google
  Gemini, and NVIDIA, structured so a future provider can be added without changing existing
  provider integrations (Constitution VII, adapter-based design per backlog acceptance baseline).
- **FR-002**: The system MUST allow an Organization OWNER to store an API credential for a supported
  provider, encrypted at rest.
- **FR-003**: The system MUST NOT return a raw credential value in any API response after initial
  submission — only masked/metadata representations (User Story 1 scenario 2, backlog acceptance
  baseline).
- **FR-004**: The system MUST allow an Organization OWNER to rotate (replace) a provider's stored
  credential; the previous credential MUST become unusable once rotation completes.
- **FR-005**: The system MUST restrict provider-credential configuration and viewing (even masked
  metadata management) to the Organization OWNER role — no other Organization/Workspace/Project role
  may configure credentials (human-confirmed scope decision).
- **FR-006**: The system MUST allow an Organization OWNER to register a model ID against a
  configured provider, with capability metadata (at minimum: context window size, streaming
  support).
- **FR-007**: A newly registered model MUST default to disabled (fail-closed, Constitution VIII/XI)
  — no model is selectable by users until an Organization OWNER explicitly enables it.
- **FR-008**: The system MUST reject enabling a model registered against a provider with no stored
  credential (User Story 2 scenario 4).
- **FR-009**: The system MUST reject any user's model selection outside the Organization's (and, if
  applicable, Workspace's) enabled-model catalog (backlog acceptance baseline "users cannot invoke
  unapproved models" — enforced here at the catalog-eligibility level; actual invocation is 011's
  scope).
- **FR-010**: When an Organization OWNER disables or removes a provider credential, the system MUST
  also disable any catalog models registered against that provider (Edge Cases). Rotation (FR-004,
  replacing a credential with a new value for the same provider) MUST NOT trigger this cascade — a
  rotated credential is presumed to still validly represent that provider until proven otherwise at
  invocation time (011's scope), so dependent catalog entries remain enabled through a rotation.
- **FR-011**: The system MUST allow an Organization OWNER to grant or revoke Workspace-level
  override permission for a specific Workspace.
- **FR-012**: Where override permission is granted, the system MUST allow a Workspace OWNER/ADMIN to
  disable (narrow) specific Organization-enabled models for their Workspace only — never to enable a
  model the Organization has not already enabled (User Story 3 scenario 3, "never widen" invariant).
- **FR-013**: Without override permission granted, the system MUST reject any Workspace-level catalog
  change attempt (User Story 3 scenario 1).
- **FR-014**: The system MUST record an auditable entry (actor, action, target provider/model,
  timestamp) for every credential configure/rotate/enable/disable and catalog register/enable/disable
  action, never including the credential value itself (Constitution XII, Edge Cases).
- **FR-015**: The system MUST validate API key format against the target provider's expected format
  before persisting it, rejecting malformed submissions (Edge Cases).
- **FR-016**: The system MUST NOT reveal the existence of an Organization's provider configuration to
  a user without valid Organization membership, consistent with the non-enumeration discipline
  established in 002-009 (applied at the Organization-membership boundary — within a known
  Organization, FR-005's role check governs, per User Story 1 scenario 4).

### Key Entities

- **AiProviderCredential**: Belongs to exactly one Organization. References a provider identifier
  (`openai`/`anthropic`/`google`/`nvidia`/future). Stores an encrypted credential value, never
  exposed raw after creation. Has configured-by actor and timestamps.
- **AiModelCatalogEntry**: Belongs to exactly one Organization. References an `AiProviderCredential`.
  Has a provider-specific model ID, capability metadata (context window, streaming support, etc.),
  and an enabled/disabled state (default disabled, FR-007).
- **AiWorkspaceModelOverride**: Belongs to exactly one Workspace and references one
  `AiModelCatalogEntry`. Narrows (disables) that model for the Workspace; cannot widen beyond the
  Organization's enabled state (FR-012).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of API responses involving a configured provider credential exclude the raw
  credential value, verified by a representative test suite covering every read/list endpoint
  touching `AiProviderCredential`.
- **SC-002**: Zero models are selectable (appear in an "enabled" catalog listing) without both a
  registered catalog entry AND a live credential for their provider, verified by a representative
  negative-path test suite (FR-008, FR-010).
- **SC-003**: 100% of credential/catalog configuration actions are restricted to the Organization
  OWNER role (or, for narrowing-only Workspace overrides, an explicitly-granted Workspace
  OWNER/ADMIN), verified by a representative authorization test suite covering allowed and denied
  paths.
- **SC-004**: 100% of credential/catalog mutations produce a corresponding audit entry, verified by a
  representative test suite, with zero audit entries ever containing a raw credential value.
- **SC-005**: A Workspace override can be demonstrated, in a representative test, to never result in
  a model being selectable within that Workspace that is not also enabled at the Organization level.

## Assumptions

- "Administrator" (PRD §17's "global administrator") is scoped per-Organization to the OWNER role,
  not a new platform-wide role — human-confirmed via AskUserQuestion this session, since Agenith's
  RBAC has no platform-wide admin concept and inventing one would be an unrequested architecture
  change.
- Credential encryption uses envelope/at-rest encryption via a mechanism to be selected at plan time
  (e.g., an application-layer symmetric-encryption library) — the specific mechanism is a plan-level
  detail, not a product decision, as long as FR-002/FR-003's guarantees hold.
- This feature stops at catalog eligibility — it does not invoke any provider API itself (no
  connectivity/quota validation beyond format checking, FR-015). Whether a stored key is actually
  valid against the live provider is discovered only at first invocation time, which is 011's scope.
- Encryption-key rotation (rotating the application-level secret used to encrypt all stored
  credentials, as distinct from FR-004's per-provider API-key rotation) is an operational/deployment
  concern outside this feature's requirements — this feature's scope is the credential data model
  and API surface, not the operational key-management lifecycle of the encryption mechanism itself.
- Model capability metadata (FR-006) is administrator-entered, not auto-discovered from the
  provider, consistent with the backlog's explicit "automatic provider discovery as source of truth"
  non-goal.
- This feature builds on 004/008's patterns as provisional dependencies (both prepared this session
  pending human review) — if human review of either materially changes the capability-matrix shape
  or encrypted-storage precedent, this feature requires revalidation.
- Agent-level further restriction of eligible models (PRD §17: "agents may restrict eligible model
  capabilities/policies further") is out of scope here — that belongs to 012 (agents/skills/runs),
  which is not yet built; this feature only defines the Organization/Workspace-level catalog those
  later agent policies will further narrow.
