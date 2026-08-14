# Research: AI Provider & Model Catalog

## Decision 1: Symmetric encryption via `cryptography` (Fernet), not a hash or external secrets manager

**Decision**: Use the Python `cryptography` package's Fernet (AES-128-CBC + HMAC, authenticated
symmetric encryption) to encrypt provider credentials at rest. The encryption key is sourced from
application configuration (an environment-provided secret, consistent with `config.py`'s existing
settings-from-env pattern), not stored in the database alongside the encrypted data.

**Rationale**: FR-002/FR-004 require the stored credential be *decryptable* for later use (011's
gateway needs the plaintext key to call providers) — a one-way hash (like `argon2-cffi`, already
used for password storage) is unsuitable since passwords are never decrypted but API keys must be.
Fernet is a well-vetted, simple, authenticated-encryption primitive requiring no new infrastructure
service (consistent with Constitution XV, Docker-first self-hosting — no external KMS dependency
introduced).

**Alternatives considered**: An external secrets manager (e.g., HashiCorp Vault) — rejected as
introducing new infrastructure with no justified need at this feature's scale, and out of step with
the "no new dependency unless genuinely needed" precedent (the need here is real, but the *simplest*
sufficient solution is preferred over an infrastructure-heavy one). Storing credentials in RustFS
(008) — rejected as a misuse of the storage adapter's contract (built for user file uploads, not
structured encrypted secrets with per-field decrypt-for-use semantics).

## Decision 2: Provider registry is a static adapter interface, no live connectivity check

**Decision**: `provider_registry.py` defines a minimal interface (provider identifier, expected key
format/regex, display metadata) for each of OpenAI/Anthropic/Google Gemini/NVIDIA. No network call
to the actual provider happens in this feature — FR-015's format validation is purely structural
(regex/length/prefix pattern), not a live API round-trip.

**Rationale**: The backlog brief's explicit non-goal ("AI gateway execution") and this feature's own
Assumptions ("whether a stored key is actually valid against the live provider is discovered only at
first invocation time... 011's scope") both establish that connectivity validation is deliberately
deferred. Building it here would blur the 010/011 boundary the backlog itself draws.

**Alternatives considered**: Live key validation at submission time (calling each provider's
lightweight auth-check endpoint) — rejected as scope creep into 011's territory, and as an
unnecessary vendor-call dependency in a feature whose entire point (per Constitution VII) is to keep
domain rules vendor-independent.

## Decision 3: Workspace override is a narrow-only delta table, not a full catalog copy

**Decision**: `AiWorkspaceModelOverride` stores only *disabled* rows (a Workspace-specific
exception list), not a full copy of the Organization's catalog. The effective catalog for a
Workspace is computed as (Organization-enabled models) MINUS (that Workspace's override-disabled
models).

**Rationale**: This makes the "never widen" invariant (FR-012) structurally impossible to violate —
there is no widen operation to guard against, since the override table has no "enable" state at all,
only "disable." Simpler and more directly enforces the spec's own invariant than a full-copy
approach would.

**Alternatives considered**: A full per-Workspace catalog copy with its own enabled/disabled state —
rejected as requiring an explicit guard-check on every write to prevent widening, when a
delta/narrow-only table makes the guard structural instead of procedural (a stronger, simpler
guarantee, consistent with 003/004's "fail-closed by construction" precedent).

## Decision 4: New dependency — `cryptography` — genuinely needed

**Decision**: Add `cryptography>=42.0,<43.0` (or current stable major) to
`apps/api/pyproject.toml`.

**Rationale**: Verified via direct inspection of `apps/api/pyproject.toml` that no existing
dependency provides reversible symmetric encryption (`argon2-cffi` is one-way password hashing only).
This is the first feature this session where a new dependency is genuinely justified rather than
avoidable — documented explicitly rather than silently added, per the codebase-wide discipline of
explaining every dependency decision in research.md.

**Alternatives considered**: Implementing AES-GCM manually via `hashlib`/`hmac` primitives already
available in the Python standard library — rejected as reinventing a security-critical primitive
that `cryptography` (a widely-audited, industry-standard package) already provides correctly; rolling
custom crypto is a security anti-pattern regardless of dependency-minimalism goals.
