# Quickstart: Organization, Workspace & Project

Validates the acceptance scenarios in `spec.md` end-to-end against a running `001`/`002`
foundation stack (`make dev-up`). Run from repo root; assumes the API base URL is
`http://localhost:${AGENITH_API_PORT:-8000}`. Requires an authenticated session cookie from a
verified `002` account (see `002`'s quickstart.md steps 1–2 first).

## 1. Bootstrap an organization (US1)

```bash
curl -s -X POST http://localhost:8000/organizations \
  -H 'Content-Type: application/json' \
  -b cookies.txt \
  -d '{"name":"Quickstart Org"}'
# -> 201 {"id":"...","name":"Quickstart Org","default_workspace_id":"..."}

curl -s -X GET http://localhost:8000/organizations -b cookies.txt
# -> 200, lists the org with role "OWNER"
```

**Expected**: exactly one Workspace exists under the new Organization (verify via step 2's list
call).

## 2. Manage workspaces (US2)

```bash
ORG_ID=<id from step 1>

curl -s -X GET "http://localhost:8000/workspaces?organization_id=$ORG_ID" -b cookies.txt
# -> 200, exactly one workspace, is_default: true

curl -s -X POST http://localhost:8000/workspaces \
  -b cookies.txt \
  -d "{\"organization_id\":\"$ORG_ID\",\"name\":\"Second Workspace\"}"
# -> 201

WORKSPACE_ID=<id from above>
curl -s -X PATCH "http://localhost:8000/workspaces/$WORKSPACE_ID" \
  -b cookies.txt -d '{"name":"Renamed Workspace"}'
# -> 200, name updated

curl -s -i -X POST "http://localhost:8000/workspaces/$WORKSPACE_ID/archive" -b cookies.txt
# -> 200 (no projects yet, archive succeeds)
```

## 3. Workspace archive blocked by active projects (FR-006)

```bash
curl -s -X POST http://localhost:8000/workspaces \
  -b cookies.txt -d "{\"organization_id\":\"$ORG_ID\",\"name\":\"Has Projects\"}"
WORKSPACE2_ID=<id from above>

curl -s -X POST http://localhost:8000/projects \
  -b cookies.txt \
  -d "{\"workspace_id\":\"$WORKSPACE2_ID\",\"name\":\"Active Project\",\"visibility\":\"PRIVATE\"}"

curl -s -i -X POST "http://localhost:8000/workspaces/$WORKSPACE2_ID/archive" -b cookies.txt
# -> 409 {"error":{"code":"workspace_has_active_projects","active_project_count":1}}
```

## 4. Manage projects and visibility (US3)

```bash
curl -s -X POST http://localhost:8000/projects \
  -b cookies.txt \
  -d "{\"workspace_id\":\"$WORKSPACE2_ID\",\"name\":\"Private Proj\",\"visibility\":\"PRIVATE\"}"
# -> 201

curl -s -X POST http://localhost:8000/projects \
  -b cookies.txt \
  -d "{\"workspace_id\":\"$WORKSPACE2_ID\",\"name\":\"Workspace Proj\",\"visibility\":\"WORKSPACE\"}"
# -> 201

PROJECT_ID=<workspace-visibility project id>
curl -s -X PATCH "http://localhost:8000/projects/$PROJECT_ID" \
  -b cookies.txt -d '{"visibility":"PRIVATE"}'
# -> 200, visibility changed
```

## 5. Listing-only WORKSPACE visibility (Clarifications decision)

```bash
# device-b.txt = a second user who is an OrganizationMembership member of $ORG_ID
# but NOT a ProjectMembership member of $PROJECT_ID

curl -s -X GET "http://localhost:8000/projects/workspaces/$WORKSPACE2_ID/projects" -b device-b.txt
# -> 200, WORKSPACE-visibility project appears with is_member: false

curl -s -i -X GET "http://localhost:8000/projects/$PROJECT_ID" -b device-b.txt
# -> 404 (listing-only: not a member, cannot read content)
```

## 6. Tenant isolation / non-enumeration (FR-011, FR-016)

```bash
# device-c.txt = a user with NO relationship to $ORG_ID at all

curl -s -i -X GET "http://localhost:8000/workspaces?organization_id=$ORG_ID" -b device-c.txt
# -> 404, not 403 (does not confirm the org exists)

curl -s -i -X GET "http://localhost:8000/projects/$PROJECT_ID" -b device-c.txt
# -> 404
```

## 7. Project switcher and home aggregation (US4)

```bash
curl -s -X GET http://localhost:8000/projects/switcher -b cookies.txt
# -> 200, lists exactly the caller's ProjectMembership projects (not listing-only ones)

curl -s -X GET http://localhost:8000/projects/home -b cookies.txt
# -> 200, has_zero_projects: false, projects array populated

# for a freshly registered user with zero projects:
curl -s -X GET http://localhost:8000/projects/home -b new-user-cookies.txt
# -> 200, has_zero_projects: true, projects: []
```

## Cleanup

```bash
rm -f cookies.txt device-b.txt device-c.txt new-user-cookies.txt
```
