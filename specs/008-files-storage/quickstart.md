# Quickstart: Files & Storage

Validates the acceptance scenarios in `spec.md` against a running `001`-`004` foundation stack
(RustFS already provisioned by `make dev-up`). Requires an authenticated session (`cookies.txt`)
with membership in a Project.

## 1. Upload a file (US1)

```bash
PROJECT_ID=<from 003's quickstart>

curl -s -X POST "http://localhost:8000/projects/$PROJECT_ID/files/upload-url" \
  -b cookies.txt \
  -d '{"filename":"design-notes.pdf","content_type":"application/pdf","size_bytes":204800}'
# -> 201 {"file_id":"...","upload_url":"https://...","expires_in":300}
FILE_ID=<file_id from above>
UPLOAD_URL=<upload_url from above>

curl -s -X PUT "$UPLOAD_URL" --upload-file ./design-notes.pdf -H "Content-Type: application/pdf"
# -> 200 (direct to RustFS, not through the API)

curl -s -X POST "http://localhost:8000/files/$FILE_ID/confirm-upload" -b cookies.txt
# -> 200, upload_confirmed_at set

curl -s -i -X POST "http://localhost:8000/projects/$PROJECT_ID/files/upload-url" \
  -b cookies.txt -d '{"filename":"huge.zip","content_type":"application/zip","size_bytes":9999999999}'
# -> 422 {"error":{"code":"file_too_large"}}
```

## 2. Download with re-validated access (US2)

```bash
curl -s -X GET "http://localhost:8000/files/$FILE_ID/download-url" -b cookies.txt
# -> 200 {"download_url":"https://...","expires_in":300}

# device-c.txt = a user with no relationship to $PROJECT_ID
curl -s -i -X GET "http://localhost:8000/files/$FILE_ID/download-url" -b device-c.txt
# -> 404 (non-enumeration)

# simulate revocation (004's revoke), then retry:
curl -s -i -X GET "http://localhost:8000/files/$FILE_ID/download-url" -b revoked-user.txt
# -> 404 (next request denied, per FR-006/US2 scenario 3)
```

## 3. Delete and retention (US3)

```bash
curl -s -X DELETE "http://localhost:8000/files/$FILE_ID" -b cookies.txt
# -> 200 {"status":"deleted"}

curl -s -i -X GET "http://localhost:8000/files/$FILE_ID/download-url" -b cookies.txt
# -> 404 (immediately stops being downloadable)

curl -s -X GET "http://localhost:8000/projects/$PROJECT_ID/files" -b cookies.txt
# -> 200, deleted file absent from listing
```

## Cleanup

```bash
rm -f cookies.txt device-c.txt revoked-user.txt design-notes.pdf
```
