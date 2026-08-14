# Research: Mobile Foundation

## Decision 1: Expo Router for navigation (authoritative, not a new choice)

**Decision**: Use Expo Router's file-based routing, matching `docs/architecture/MOBILE.md`'s and
`apps/mobile/README.md`'s already-stated stack.

**Rationale**: Both source documents predate this feature and explicitly commit to this choice
("React Native + Expo + Expo Router... final package versions are selected during the mobile
foundation spec" — i.e., this feature pins versions, not the navigation library itself). No
alternative was evaluated since the architecture decision was already made.

**Alternatives considered**: N/A — authoritative source already decided this.

## Decision 2: Expo SecureStore for session token persistence

**Decision**: `src/auth/` wraps Expo's `SecureStore` API exclusively for token read/write — no
`AsyncStorage` or other unencrypted persistence path exists anywhere in the auth code.

**Rationale**: FR-002 requires platform-secure storage (iOS Keychain / Android Keystore) per the
backlog's explicit acceptance baseline. Expo SecureStore is the standard, Expo-native wrapper for
exactly this (backed by Keychain/Keystore under the hood) — no third-party library needed beyond
what Expo itself provides.

**Alternatives considered**: `expo-secure-store` alternatives like `react-native-keychain` directly
— rejected as redundant; Expo's own SecureStore already wraps the same platform primitives and
avoids a non-Expo-managed native dependency, consistent with staying within the Expo managed
workflow `docs/architecture/MOBILE.md` commits to.

## Decision 3: Shared API contract mechanism deferred to implementation, not blocking this spec

**Decision**: The exact mechanism for sharing API contract types between `apps/web` and
`apps/mobile` (a shared TypeScript package, OpenAPI-generated client, or hand-synced types) is
resolved during implementation, not fixed in this plan.

**Rationale**: The backlog brief itself says "shared API client/contracts **where viable**" —
acknowledging this may not be fully achievable depending on tooling constraints discovered during
implementation. FR-013's actual requirement (mobile calls the same versioned endpoints, with no
contract divergence) is satisfiable regardless of which specific code-sharing mechanism is chosen,
so fixing it now would be a premature technical commitment not required by any acceptance scenario.

**Alternatives considered**: Mandating a specific shared-package structure now — rejected as
over-specifying a plan-level implementation detail the backlog itself flags as conditional
("where viable").

## Decision 4: No offline data caching/sync

**Decision**: The app does not persist Project/Idea/Task data locally for offline use — only the
session token is persisted (Decision 2). "Offline state" (FR-011) means detecting and clearly
communicating connectivity loss, not maintaining a working offline copy of data.

**Rationale**: Backlog's own wording is "basic error/offline states," not "offline mode" or
"offline-first" — and no acceptance scenario requires viewing/editing data without connectivity.
Building real offline sync would be a substantially larger, unrequested scope (conflict resolution,
local database, sync protocol) that this feature's sources do not call for.

**Alternatives considered**: A local SQLite cache with background sync — rejected as solving a
problem no requirement poses, and as introducing exactly the kind of premature complexity this
session's features have consistently avoided elsewhere (e.g., 012's Decision 2 on background job
queues).
