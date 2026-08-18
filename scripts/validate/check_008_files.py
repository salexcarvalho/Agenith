"""Feature 008 — Files & Storage.

Mirrors specs/008-files-storage/quickstart.md sections 1-3.

The API mints presigned RustFS URLs using the container-internal `RUSTFS_ENDPOINT`
(`http://rustfs:9000`, only resolvable inside the Compose network), so this script rewrites the
host portion to the Compose-mapped host port before connecting, while keeping the original
`Host` header — S3 SigV4 presigned-URL signatures cover the `Host` header, so changing it would
invalidate the signature even though the path/query (bucket, key, signature) are unaffected by
which network route reaches the same object store.
"""
from __future__ import annotations

import urllib.error
import urllib.parse
import urllib.request

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap
from harness import Report

RUSTFS_HOST_PORT = "localhost:9002"  # docker-compose.dev.yml: ${AGENITH_RUSTFS_PORT:-9002}:9000


def _put_to_rustfs(url: str, data: bytes, content_type: str) -> int:
    parsed = urllib.parse.urlsplit(url)
    original_host = parsed.netloc
    rewritten = parsed._replace(netloc=RUSTFS_HOST_PORT).geturl()
    req = urllib.request.Request(
        rewritten, data=data, method="PUT", headers={"Content-Type": content_type, "Host": original_host}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("008 files-storage")
    owner, _org, _workspace, project = _bootstrap(suffix, "t8owner")
    project_id = project["id"]

    # --- 1. Upload a file (US1) ---
    status, upload_req, _ = owner.post(
        f"/projects/{project_id}/files/upload-url",
        {"filename": "design-notes.pdf", "content_type": "application/pdf", "size_bytes": 204800},
    )
    report.expect_status("request upload URL returns 201", status, 201, upload_req)
    file_id = (upload_req or {}).get("file_id")
    upload_url = (upload_req or {}).get("upload_url")
    report.check("upload_url is a presigned RustFS URL", bool(upload_url and "rustfs" in upload_url), f"upload_url={upload_url!r}")

    body = b"%PDF-1.4 fake pdf content for E2E validation\n" * 100
    put_status = _put_to_rustfs(upload_url, body, "application/pdf")
    report.check("the real PUT to the presigned URL succeeds against RustFS", put_status in (200, 204), f"put_status={put_status}")

    status, confirmed, _ = owner.post(f"/files/{file_id}/confirm-upload", {})
    report.expect_status("confirm-upload returns 200", status, 200, confirmed)
    report.check(
        "confirmed file response has the expected shape",
        (confirmed or {}).get("original_filename") == "design-notes.pdf"
        and (confirmed or {}).get("content_type") == "application/pdf",
        f"confirmed={confirmed!r}",
    )

    status, confirm_again, _ = owner.post(f"/files/{file_id}/confirm-upload", {})
    report.expect_status("re-confirming an already-confirmed file is rejected", status, 404, confirm_again)

    status, too_large, _ = owner.post(
        f"/projects/{project_id}/files/upload-url",
        {"filename": "huge.zip", "content_type": "application/zip", "size_bytes": 9999999999},
    )
    report.expect_status("declaring an oversized file is rejected", status, 422, too_large)
    report.check("rejection names file_too_large", "file_too_large" in str(too_large), f"body={too_large!r}")

    # --- 2. Download with re-validated access (US2) ---
    status, download, _ = owner.get(f"/files/{file_id}/download-url")
    report.expect_status("request download URL returns 200", status, 200, download)
    download_url = (download or {}).get("download_url")

    get_status = None
    if download_url:
        parsed = urllib.parse.urlsplit(download_url)
        original_host = parsed.netloc
        rewritten = parsed._replace(netloc=RUSTFS_HOST_PORT).geturl()
        req = urllib.request.Request(rewritten, headers={"Host": original_host})
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                get_status = response.status
                fetched = response.read()
        except urllib.error.HTTPError as error:
            get_status = error.code
            fetched = b""
    report.check("the real GET on the presigned download URL returns the uploaded bytes", get_status == 200 and fetched == body, f"get_status={get_status}")

    outsider = new_verified_user(suffix, "t8outsider")
    status, outsider_download, _ = outsider.get(f"/files/{file_id}/download-url")
    report.expect_status(
        "an unrelated user gets 404, not 403, requesting a download URL", status, 404, outsider_download
    )

    # --- 3. Delete and retention (US3) ---
    status, deleted, _ = owner.delete(f"/files/{file_id}")
    report.expect_status("delete returns 200", status, 200, deleted)

    status, download_after_delete, _ = owner.get(f"/files/{file_id}/download-url")
    report.expect_status(
        "a deleted file immediately stops being downloadable", status, 404, download_after_delete
    )

    status, listing, _ = owner.get(f"/projects/{project_id}/files")
    report.expect_status("project file listing returns 200", status, 200, listing)
    ids_listed = {f["id"] for f in (listing or {}).get("files", [])}
    report.check("the deleted file is absent from the listing", file_id not in ids_listed, f"ids_listed={ids_listed!r}")

    return report, {}
