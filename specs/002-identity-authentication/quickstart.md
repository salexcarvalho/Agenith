# Quickstart: Identity & Authentication

Validates the acceptance scenarios in `spec.md` end-to-end against a running `001` foundation
stack (`make dev-up`). Run from repo root; assumes the API base URL is
`http://localhost:${AGENITH_API_PORT:-8000}`.

## 1. Register and verify (US1)

```bash
curl -s -X POST http://localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"quickstart@example.com","password":"Str0ng!Pass"}'
# -> 201 {"status":"registered","verification_required":true}
```

Retrieve the verification token from the test SMTP sink (or a dev-only endpoint/log line, per
implementation), then:

```bash
curl -s -X POST http://localhost:8000/auth/verify-email \
  -H 'Content-Type: application/json' \
  -d '{"token":"<token>"}'
# -> 200 {"status":"verified"}
```

**Expected**: attempting to log in before verification returns 403 `email_not_verified`; after
verification, login succeeds (see step 2).

## 2. Login, authenticated request, logout (US2)

```bash
curl -s -i -X POST http://localhost:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"quickstart@example.com","password":"Str0ng!Pass"}' \
  -c cookies.txt
# -> 200, Set-Cookie present, body includes session_token

curl -s -X GET http://localhost:8000/auth/sessions -b cookies.txt
# -> 200, lists exactly one session, is_current: true

curl -s -X POST http://localhost:8000/auth/logout -b cookies.txt
# -> 200

curl -s -i -X GET http://localhost:8000/auth/sessions -b cookies.txt
# -> 401, the same cookie no longer grants access
```

## 3. Wrong password / account enumeration (SC-006)

```bash
curl -s -i -X POST http://localhost:8000/auth/login \
  -d '{"email":"quickstart@example.com","password":"wrong"}'
# -> 401, generic message

curl -s -i -X POST http://localhost:8000/auth/register \
  -d '{"email":"quickstart@example.com","password":"Str0ng!Pass2"}'
curl -s -i -X POST http://localhost:8000/auth/register \
  -d '{"email":"never-registered@example.com","password":"Str0ng!Pass2"}'
# -> compare both responses: status/shape must not reveal which email was already registered
```

## 4. Password reset (US3)

```bash
curl -s -X POST http://localhost:8000/auth/password-reset/request \
  -d '{"email":"quickstart@example.com"}'
# -> 200 {"status":"ok"}

curl -s -X POST http://localhost:8000/auth/password-reset/request \
  -d '{"email":"never-registered@example.com"}'
# -> 200 {"status":"ok"}, identical shape, no email sent for the second case
```

Retrieve the reset token, then:

```bash
curl -s -X POST http://localhost:8000/auth/password-reset/confirm \
  -d '{"token":"<reset-token>","new_password":"NewStr0ng!Pass"}'
# -> 200

# old password must now fail:
curl -s -i -X POST http://localhost:8000/auth/login \
  -d '{"email":"quickstart@example.com","password":"Str0ng!Pass"}'
# -> 401

# new password must succeed, AND any pre-reset session must be dead (FR-014):
curl -s -i -X GET http://localhost:8000/auth/sessions -b cookies.txt
# -> 401 (old cookie from step 2, now revoked)
```

## 5. Session listing and revoke (US4)

```bash
# log in twice (two separate cookie jars simulate two devices)
curl -s -c device-a.txt -X POST http://localhost:8000/auth/login -d '{...}'
curl -s -c device-b.txt -X POST http://localhost:8000/auth/login -d '{...}'

curl -s -X GET http://localhost:8000/auth/sessions -b device-a.txt
# -> 200, two sessions listed

SESSION_B_ID=<id from listing>
curl -s -X DELETE http://localhost:8000/auth/sessions/$SESSION_B_ID -b device-a.txt
# -> 200

curl -s -i -X GET http://localhost:8000/auth/sessions -b device-b.txt
# -> 401, device-b session is gone; device-a still works
```

## 6. Rate limiting (FR-018)

```bash
for i in $(seq 1 6); do
  curl -s -i -X POST http://localhost:8000/auth/login \
    -d '{"email":"quickstart@example.com","password":"wrong"}' | head -1
done
# -> first 5 return 401; the 6th returns 429 with Retry-After
```

**Expected**: an `AuthAuditEvent` with `event_type: rate_limit_blocked` exists for this account
after the 6th attempt (verify via DB query or an internal audit-listing capability once built).

## 7. i18n (SC-005)

The API never returns localized prose: it answers with stable, language-neutral `error.code`
values, and the copy lives in the Web catalog (Constitution XIII). So `Accept-Language` on a
curl call proves nothing — validate this in the Web UI instead.

```bash
# contract side: every code the API can emit is one the Web catalog translates
cd apps/web && npm test -- tests/i18n/error-code-coverage.test.ts
```

Then, in the browser at `http://localhost:5173`: submit a wrong password and a policy-violating
password with the language control set to `pt-BR`, confirm both messages render in Portuguese,
switch to `en-US` and confirm English. No raw `error.code` may ever be visible to the user.

## Cleanup

```bash
rm -f cookies.txt device-a.txt device-b.txt
```
