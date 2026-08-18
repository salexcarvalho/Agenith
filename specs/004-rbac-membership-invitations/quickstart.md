# Quickstart: RBAC, Membership & Invitations

Validates the acceptance scenarios in `spec.md` end-to-end against a running `001`/`002`/`003`
foundation stack (`make dev-up`). Run from repo root; API base URL
`http://localhost:${AGENITH_API_PORT:-8000}`. Requires two authenticated sessions: `owner.txt`
(the Organization owner who created the org/workspace/project in 003's quickstart) and
`invitee.txt` (a second verified `002` account with no prior relationship to the Organization).

## 1. Assign roles (US1)

```bash
ORG_ID=<from 003's quickstart>
MEMBER_USER_ID=<a second Organization member's user id>

curl -s -X PATCH "http://localhost:8000/organizations/$ORG_ID/members/$MEMBER_USER_ID" \
  -b owner.txt -d '{"role":"ADMIN"}'
# -> 200

# attempting to demote the sole remaining OWNER:
curl -s -i -X PATCH "http://localhost:8000/organizations/$ORG_ID/members/$OWNER_USER_ID" \
  -b owner.txt -d '{"role":"MEMBER"}'
# -> 409 {"error":{"code":"last_owner_required"}}
```

## 2. Propose an invitation (US2)

```bash
PROJECT_ID=<from 003's quickstart>
INVITEE_USER_ID=<invitee's user id>

curl -s -X POST "http://localhost:8000/projects/$PROJECT_ID/invitations" \
  -b owner.txt \
  -d "{\"invitee_user_id\":\"$INVITEE_USER_ID\",\"suggested_role\":\"EDITOR\"}"
# -> 201 {"id":"...","state":"pending",...}
INVITATION_ID=<id from above>

# duplicate proposal for the same pending pair:
curl -s -i -X POST "http://localhost:8000/projects/$PROJECT_ID/invitations" \
  -b owner.txt \
  -d "{\"invitee_user_id\":\"$INVITEE_USER_ID\",\"suggested_role\":\"VIEWER\"}"
# -> 409 {"error":{"code":"invitation_already_pending"}}
```

## 3. Project Manager approves (US3)

```bash
curl -s -X POST "http://localhost:8000/projects/$PROJECT_ID/invitations/$INVITATION_ID/approve" \
  -b owner.txt
# -> 200 {"state":"approved",...}

# invitee has NOT gained access yet:
curl -s -i -X GET "http://localhost:8000/projects/$PROJECT_ID" -b invitee.txt
# -> 404 (approval alone does not grant access, FR-010)
```

## 4. Invitee accepts (US4)

```bash
curl -s -X POST "http://localhost:8000/invitations/$INVITATION_ID/accept" -b invitee.txt
# -> 200 {"project_id":"...","role":"EDITOR","organization_membership_created":true,
#         "workspace_membership_created":true}

curl -s -i -X GET "http://localhost:8000/projects/$PROJECT_ID" -b invitee.txt
# -> 200 (invitee now has access)
```

## 5. Expiry and cancel (US5)

```bash
# propose a second invitation, then cancel it before decision:
curl -s -X POST "http://localhost:8000/projects/$PROJECT_ID/invitations" \
  -b owner.txt -d "{\"invitee_user_id\":\"$OTHER_USER_ID\",\"suggested_role\":\"VIEWER\"}"
INVITATION2_ID=<id>

curl -s -X POST "http://localhost:8000/projects/$PROJECT_ID/invitations/$INVITATION2_ID/cancel" \
  -b owner.txt
# -> 200 {"state":"canceled"}

curl -s -i -X POST "http://localhost:8000/projects/$PROJECT_ID/invitations/$INVITATION2_ID/approve" \
  -b owner.txt
# -> 409 {"error":{"code":"invitation_not_pending"}} (canceled is terminal)
```

## 6. Revoke membership

```bash
curl -s -X POST "http://localhost:8000/projects/$PROJECT_ID/members/$INVITEE_USER_ID/revoke" \
  -b owner.txt
# -> 200 {"status":"revoked"}

curl -s -i -X GET "http://localhost:8000/projects/$PROJECT_ID" -b invitee.txt
# -> 404 (access denied on next request, FR-016/SC-004)
```

## 7. Audit trail

```bash
curl -s -X GET http://localhost:8000/authorization-audit-events -b owner.txt
# optionally narrow to one Organization:
curl -s -X GET "http://localhost:8000/authorization-audit-events?organization_id=$ORG_ID" -b owner.txt
# -> 200, includes role_assigned, invitation_proposed, invitation_approved,
#    invitation_accepted, invitation_canceled, membership_revoked events with
#    actor/subject/timestamps (FR-017)
```

## Cleanup

```bash
rm -f owner.txt invitee.txt
```
