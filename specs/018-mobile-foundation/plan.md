# Implementation Plan: Mobile Foundation

**Branch**: `018-mobile-foundation` | **Date**: 2026-08-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/018-mobile-foundation/spec.md`

## Summary

Scaffolds the greenfield Expo + Expo Router mobile application (per `docs/architecture/MOBILE.md`'s
already-stated stack — not this feature's own choice, an authoritative source), implementing
authentication against 002's existing API, Organization/Workspace/Project navigation matching 003's
tenancy, and pt-BR/en-US + light/dark/system theme reusing 005's translation-key structure. Session
tokens use Expo SecureStore. No new backend endpoints — this is a frontend-only consumer of
already-implemented (002) and provisionally-prepared (003, 005) API contracts.

## Technical Context

**Language/Version**: TypeScript, React Native (Expo SDK — current stable at implementation time),
Expo Router for navigation.

**Primary Dependencies**: Expo, Expo Router, Expo SecureStore (secure token storage, FR-002). A
shared API-contract mechanism reused from Web where viable (Assumptions — exact sharing approach is
a plan-level detail resolved during implementation, e.g., a shared TypeScript types package or
generated client, not re-litigated here since it doesn't change this spec's behavioral
requirements).

**Storage**: No new backend storage — this feature is mobile-client-only. Local device storage:
Expo SecureStore for the session token (FR-002); no local database/offline cache (Assumptions — no
offline data sync required).

**Testing**: React Native Testing Library (or Expo's recommended test setup) for component/
navigation tests, mirroring 005's Vitest+RTL precedent adapted to the mobile testing toolchain.

**Target Platform**: iOS and Android via Expo (managed workflow, consistent with
`docs/architecture/MOBILE.md`'s stated stack).

**Project Type**: Mobile application — the first feature in this session's queue targeting
`apps/mobile/` rather than `apps/web/` or `apps/api/`.

**Performance Goals**: No new performance target — standard mobile app responsiveness
expectations, no specific numeric target given by any source.

**Constraints**: FR-002 requires SecureStore be the ONLY token-persistence path — no fallback to
`AsyncStorage` or plain storage under any code path. FR-013 requires the API client consume the same
versioned contracts as Web, with no mobile-specific contract divergence.

**Scale/Scope**: One new mobile application (`apps/mobile/`), no backend changes. Consumes
002 (auth, final/implemented), 003 (tenancy, provisional), 005 (i18n/theme, provisional).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | N/A | No AI/agent involvement in this feature |
| III | Human-in-the-loop is a domain primitive | N/A | Not applicable |
| IV | Tenant and project isolation | Pass | FR-005 mobile navigation reflects the same server-enforced tenancy visibility as Web — no client-side-only trust of membership data |
| V | API-first architecture | Pass | This feature is the direct proof of API-first design — mobile consumes the exact same contracts as Web (FR-013), no new backend surface |
| VI | Modular monolith before microservices | N/A | Mobile is a separate deployable client per `ARCHITECTURE.md`'s "Mobile is built/distributed separately and consumes the public API" — not a backend module |
| VII | Domain rules do not depend on vendors | Pass | No business logic is duplicated on mobile (`docs/architecture/MOBILE.md`'s explicit "do not duplicate business rules in the app") — mobile is a thin client over the API |
| VIII | Administrator-governed AI | N/A | No AI in this feature |
| IX | Agents and skills are controlled capabilities | N/A | Not applicable |
| X | Data changes are migration-first | N/A | No backend data changes in this feature |
| XI | Security by default | Pass | FR-002's SecureStore-only guarantee is the feature's central security property |
| XII | Auditability and traceability | N/A | No new server-side auditable actions — mobile reuses 002/003's existing audited flows as-is |
| XIII | i18n from first UI implementation | Pass | This feature is a direct implementation of this principle for the mobile surface (FR-008), reusing 005's translation-key structure rather than duplicating it |
| XIV | Accessible light/dark UI | Pass | FR-009/FR-010 implement theme parity with Web from this feature's first mobile UI |
| XV | Docker-first self-hosting | N/A | Mobile is not a Docker-deployed component (distributed via app stores/Expo, per `ARCHITECTURE.md`) |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | Mobile consumes existing contracts, introduces none of its own that Web or other clients would need to honor |
| XVIII | Source-of-truth is explicit | Pass | Mobile holds no authoritative state of its own — PostgreSQL via the API remains sole source of truth, mobile's local storage is session-token-only |
| XIX | Storage is S3-compatible by contract | N/A | Not applicable to this feature |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation; `docs/architecture/MOBILE.md` already anticipated and is not contradicted |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/018-mobile-foundation/
├── plan.md
├── research.md
├── data-model.md          # notes no new backend entities (frontend-only feature)
├── quickstart.md
├── contracts/              # documents which EXISTING API contracts mobile consumes, introduces none new
└── tasks.md
```

### Source Code (repository root)

```text
apps/mobile/
├── app/                     # Expo Router file-based routes
│   ├── (auth)/
│   │   └── sign-in.tsx
│   ├── (tabs)/
│   │   ├── organizations/index.tsx
│   │   ├── organizations/[orgId]/workspaces/index.tsx
│   │   └── .../projects/[projectId]/index.tsx   # minimal Project overview (FR-006)
│   └── _layout.tsx
├── src/
│   ├── auth/                # session handling, SecureStore wrapper, auth API client calls
│   ├── api/                 # shared API client (Assumptions — exact sharing mechanism TBD at
│   │                       # implementation time)
│   ├── i18n/                # reuses 005's translation-key structure/messages
│   ├── theme/                # reuses 005's theme token structure
│   └── navigation/           # tenancy-hierarchy navigation logic
├── app.json / app.config.ts
└── package.json

apps/mobile/__tests__/
```

**Structure Decision**: Expo Router file-based routing (per `docs/architecture/MOBILE.md`'s stated
stack, not a new decision). `src/i18n/` and `src/theme/` deliberately mirror 005's structure/key
naming rather than inventing a parallel scheme, satisfying FR-008/FR-009's "reuse, not duplicate"
requirement.

## Testing Strategy

Per Constitution V/XI/XIII/XIV and FR-002/FR-005/FR-011/FR-013, tests are required. Minimum
scenarios beyond standard positive-path rendering:

1. **Token storage mechanism**: a code-level/behavioral test confirms SecureStore is the only
   write path for the session token — no `AsyncStorage` fallback exists (FR-002, SC-002).
2. **Auth-failure redirect**: a mocked 401/expired-token API response routes the user to sign-in
   and clears the stored token (FR-004, Edge Cases).
3. **Tenancy-accurate navigation**: multi-Organization/Workspace/Project fixtures produce
   navigation exactly matching membership, no superset/subset (FR-005, SC-003).
4. **Empty state**: a user with zero Organizations sees a defined empty state, not a blank/broken
   screen (FR-007).
5. **Language/theme parity**: rendered text/theme for a given account preference matches 005's
   established Web behavior for the same preference values (FR-008, FR-009, SC-005).
6. **Pre-auth fallback**: sign-in screen (no account context yet) falls back to device system
   language/theme (FR-010).
7. **Error/offline states**: simulated connectivity failure and simulated 4xx/5xx responses each
   produce a distinguishable, non-crashing error state with retry (FR-011, FR-012, SC-004).
8. **No mobile-only auth endpoint**: a code-structure/contract test confirms the mobile API client
   calls the same endpoints Web's client calls for authentication (FR-001, FR-013, SC-001).

## Complexity Tracking

*No violations — table omitted.*
