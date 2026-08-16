# Data Model: Workspace Navigation & Visual Structural Review

## UserProfile (new)

Additive projection of the existing `User` entity (feature 002). One row per user, created
lazily on first access (default display name = null, falls back to email in the UI per FR-009).

| Field | Type | Notes |
|---|---|---|
| `user_id` | UUID (PK, FK → `users.id`) | 1:1 with `User` |
| `display_name` | text, nullable | Falls back to email when null (spec Edge Cases) |
| `avatar_object_key` | text, nullable | Key into the S3-compatible storage port; null = no avatar uploaded, UI falls back to initials |
| `avatar_content_type` | text, nullable | Set together with `avatar_object_key`; validated the same way file uploads are in spec 008 |
| `updated_at` | timestamptz | |

**Validation rules**:
- `display_name`, when set, is non-empty after trim, max 100 chars (matches existing text-field conventions in the codebase, e.g. project/workspace name limits).
- `avatar_object_key`/`avatar_content_type` are set and cleared together — never one without the other.

**State transitions**: none (simple mutable projection, no lifecycle/state machine).

## Project (existing entity — no change)

**Correction (found during implementation)**: no mutation was added. `PATCH /projects/{id}`
(rename, `PROJECT_MANAGER`-gated) already existed since feature 004 — see research.md's
correction note. This feature's Settings UI consumes that existing endpoint as-is.

## Relationships

```
User (1) ── (0..1) UserProfile
Project (1) ── (0..1) rename event  [not persisted as history — current name only]
```

No new relationships to Organization/Workspace/Project tenancy entities — `UserProfile` is
account-scoped, not tenant-scoped, consistent with Constitution IV (tenant isolation applies to
Organization/Workspace/Project resources; a user's own profile is neither).

## Migration

`apps/api/migrations/versions/0018_user_profiles.py` — additive only:
- `CREATE TABLE user_profiles` as above, `user_id` PK/FK with `ON DELETE CASCADE` (matches the
  existing convention for user-owned rows, e.g. `user_preferences`).
- No changes to any existing table.
- Downgrade drops the table cleanly (tested the same way every prior migration in this project is,
  per `apps/api/tests/test_migrations.py`'s upgrade/downgrade-clean convention).
