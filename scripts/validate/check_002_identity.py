"""Feature 002 — Identity & Authentication.

Mirrors specs/002-identity-authentication/quickstart.md sections 1-7.
"""
from __future__ import annotations

import re
import time

from harness import Report, Session, mailpit_body, mailpit_purge, mailpit_search

PASSWORD = "Str0ng!Pass"
NEW_PASSWORD = "NewStr0ng!Pass"
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_\-]{20,}")


def _token_for(email: str, kind: str, attempts: int = 40) -> str | None:
    """Newest token delivered to `email` whose message mentions `kind`.

    Polls rather than reading once: SMTP delivery and Mailpit's search index both lag the API
    response that triggered the mail by a beat.
    """
    for _ in range(attempts):
        for message in mailpit_search(email):
            body = mailpit_body(message["ID"])
            if kind.lower() not in body.lower():
                continue
            candidates = TOKEN_PATTERN.findall(body)
            if candidates:
                return max(candidates, key=len)
        time.sleep(0.5)
    return None


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("002 identity-authentication")
    email = f"qs-{suffix}@example.com"
    unknown = f"never-{suffix}@example.com"
    untouched = f"untouched-{suffix}@example.com"
    mailpit_purge()

    # --- 1. Register and verify (US1) ---
    anon = Session("anon")
    status, body, _ = anon.post("/auth/register", {"email": email, "password": PASSWORD})
    report.expect_status("register returns 201", status, 201, body)
    report.check(
        "register reports verification is required",
        isinstance(body, dict) and body.get("verification_required") is True,
        f"body={body!r}",
    )

    status, body, _ = anon.post("/auth/login", {"email": email, "password": PASSWORD})
    report.expect_status("login before verification is refused", status, 403, body)
    report.check(
        "refusal names email_not_verified",
        "email_not_verified" in str(body),
        f"body={body!r}",
    )

    token = _token_for(email, "verif")
    if token is None:
        report.skip("verify-email", "no verification email captured in Mailpit")
        return report, {}
    status, body, _ = anon.post("/auth/verify-email", {"token": token})
    report.expect_status("verify-email returns 200", status, 200, body)

    # --- 2. Login, authenticated request, logout (US2) ---
    device_a = Session("device-a")
    status, body, headers = device_a.post("/auth/login", {"email": email, "password": PASSWORD})
    report.expect_status("login after verification returns 200", status, 200, body)
    report.check("login sets a session cookie", device_a.csrf is not None, f"headers={headers}")
    user_id = body.get("user_id") if isinstance(body, dict) else None

    status, body, _ = device_a.get("/auth/sessions")
    report.expect_status("session listing returns 200", status, 200, body)
    sessions = body if isinstance(body, list) else (body or {}).get("sessions", [])
    report.check(
        "exactly one session, flagged current",
        len(sessions) == 1 and sessions[0].get("is_current") is True,
        f"sessions={sessions!r}",
    )

    status, body, _ = device_a.post("/auth/logout")
    report.expect_status("logout returns 200/204", status, (200, 204), body)
    status, body, _ = device_a.get("/auth/sessions")
    report.expect_status("logged-out cookie no longer grants access", status, 401, body)

    # --- 3. Wrong password / account enumeration (SC-006) ---
    status, wrong_body, _ = anon.post("/auth/login", {"email": email, "password": "wrong"})
    report.expect_status("wrong password returns 401", status, 401, wrong_body)

    dup_status, dup_body, _ = anon.post("/auth/register", {"email": email, "password": PASSWORD})
    new_status, new_body, _ = anon.post("/auth/register", {"email": unknown, "password": PASSWORD})
    report.check(
        "re-registering a known email is indistinguishable from a new one",
        dup_status == new_status and _shape(dup_body) == _shape(new_body),
        f"known={dup_status}:{dup_body!r} unknown={new_status}:{new_body!r}",
    )

    # --- 4. Password reset (US3) ---
    known_status, known_body, _ = anon.post("/auth/password-reset/request", {"email": email})
    unknown_status, unknown_body, _ = anon.post("/auth/password-reset/request", {"email": untouched})
    report.expect_status("reset request for a known email returns 200/204", known_status, (200, 204), known_body)
    report.check(
        "reset request does not reveal whether the account exists",
        known_status == unknown_status and _shape(known_body) == _shape(unknown_body),
        f"known={known_status}:{known_body!r} unknown={unknown_status}:{unknown_body!r}",
    )
    report.check(
        "no reset email is sent for an unknown address",
        not mailpit_search(untouched),
        "Mailpit holds a message for an address that was never registered",
    )

    live = Session("pre-reset")
    live.post("/auth/login", {"email": email, "password": PASSWORD})
    reset_token = _token_for(email, "reset")
    if reset_token is None:
        report.skip("password-reset/confirm", "no reset email captured in Mailpit")
    else:
        status, body, _ = anon.post(
            "/auth/password-reset/confirm", {"token": reset_token, "new_password": NEW_PASSWORD}
        )
        report.expect_status("reset confirm returns 200/204", status, (200, 204), body)
        status, body, _ = anon.post("/auth/login", {"email": email, "password": PASSWORD})
        report.expect_status("old password is rejected after reset", status, 401, body)
        status, body, _ = live.get("/auth/sessions")
        report.expect_status("pre-reset session is revoked (FR-014)", status, 401, body)

    password = NEW_PASSWORD if reset_token else PASSWORD

    # --- 5. Session listing and revoke (US4) ---
    a, b = Session("a"), Session("b")
    a.post("/auth/login", {"email": email, "password": password})
    b.post("/auth/login", {"email": email, "password": password})
    status, body, _ = a.get("/auth/sessions")
    listed = body if isinstance(body, list) else (body or {}).get("sessions", [])
    report.check("both devices are listed", len(listed) == 2, f"sessions={listed!r}")
    other = next((s for s in listed if not s.get("is_current")), None)
    if other is None:
        report.skip("revoke another session", "listing did not expose a non-current session")
    else:
        status, body, _ = a.delete(f"/auth/sessions/{other['id']}")
        report.expect_status("revoking the other session returns 200/204", status, (200, 204), body)
        status, body, _ = b.get("/auth/sessions")
        report.expect_status("revoked device is locked out", status, 401, body)
        status, body, _ = a.get("/auth/sessions")
        report.expect_status("revoking device stays authenticated", status, 200, body)

    # --- 6. Rate limiting (FR-018) ---
    limiter_email = f"rl-{suffix}@example.com"
    anon.post("/auth/register", {"email": limiter_email, "password": PASSWORD})
    codes = [
        anon.post("/auth/login", {"email": limiter_email, "password": "wrong"})[0]
        for _ in range(6)
    ]
    report.check(
        "repeated bad logins end in 429, not endless 401s",
        codes[-1] == 429,
        f"status sequence={codes}",
    )

    # --- 7. i18n (SC-005) ---
    # The API is language-neutral by design (Constitution XIII): it returns `error.code`, and
    # the Web catalog owns the copy. So the check here is the contract, not the prose — every
    # code this API emits must be one the Web side knows how to translate. The prose itself is
    # covered by apps/web tests/i18n/error-code-coverage.test.ts.
    _, wrong_body, _ = anon.post("/auth/login", {"email": email, "password": "wrong"})
    report.check(
        "auth errors carry a stable, language-neutral code",
        _code(wrong_body) == "invalid_credentials",
        f"body={wrong_body!r}",
    )
    report.check(
        "no localized prose leaks into the API response",
        not _message(wrong_body),
        f"unexpected human-readable message in {wrong_body!r}",
    )

    return report, {}
    status, body, _ = anon.post("/auth/verify-email", {"token": token})
    report.expect_status("verify-email returns 200", status, 200, body)

    # --- 2. Login, authenticated request, logout (US2) ---
    device_a = Session("device-a")
    status, body, headers = device_a.post("/auth/login", {"email": email, "password": PASSWORD})
    report.expect_status("login after verification returns 200", status, 200, body)
    report.check("login sets a session cookie", device_a.csrf is not None, f"headers={headers}")
    user_id = body.get("user_id") if isinstance(body, dict) else None

    status, body, _ = device_a.get("/auth/sessions")
    report.expect_status("session listing returns 200", status, 200, body)
    sessions = body if isinstance(body, list) else (body or {}).get("sessions", [])
    report.check(
        "exactly one session, flagged current",
        len(sessions) == 1 and sessions[0].get("is_current") is True,
        f"sessions={sessions!r}",
    )

    status, body, _ = device_a.post("/auth/logout")
    report.expect_status("logout returns 200/204", status, (200, 204), body)
    status, body, _ = device_a.get("/auth/sessions")
    report.expect_status("logged-out cookie no longer grants access", status, 401, body)

    # --- 3. Wrong password / account enumeration (SC-006) ---
    status, wrong_body, _ = anon.post("/auth/login", {"email": email, "password": "wrong"})
    report.expect_status("wrong password returns 401", status, 401, wrong_body)

    dup_status, dup_body, _ = anon.post("/auth/register", {"email": email, "password": PASSWORD})
    new_status, new_body, _ = anon.post("/auth/register", {"email": unknown, "password": PASSWORD})
    report.check(
        "re-registering a known email is indistinguishable from a new one",
        dup_status == new_status and _shape(dup_body) == _shape(new_body),
        f"known={dup_status}:{dup_body!r} unknown={new_status}:{new_body!r}",
    )

    # --- 4. Password reset (US3) ---
    known_status, known_body, _ = anon.post("/auth/password-reset/request", {"email": email})
    unknown_status, unknown_body, _ = anon.post("/auth/password-reset/request", {"email": untouched})
    report.expect_status("reset request for a known email returns 200/204", known_status, (200, 204), known_body)
    report.check(
        "reset request does not reveal whether the account exists",
        known_status == unknown_status and _shape(known_body) == _shape(unknown_body),
        f"known={known_status}:{known_body!r} unknown={unknown_status}:{unknown_body!r}",
    )
    report.check(
        "no reset email is sent for an unknown address",
        not mailpit_search(untouched),
        "Mailpit holds a message for an address that was never registered",
    )

    live = Session("pre-reset")
    live.post("/auth/login", {"email": email, "password": PASSWORD})
    reset_token = _token_for(email, "reset")
    if reset_token is None:
        report.skip("password-reset/confirm", "no reset email captured in Mailpit")
    else:
        status, body, _ = anon.post(
            "/auth/password-reset/confirm", {"token": reset_token, "new_password": NEW_PASSWORD}
        )
        report.expect_status("reset confirm returns 200/204", status, (200, 204), body)
        status, body, _ = anon.post("/auth/login", {"email": email, "password": PASSWORD})
        report.expect_status("old password is rejected after reset", status, 401, body)
        status, body, _ = live.get("/auth/sessions")
        report.expect_status("pre-reset session is revoked (FR-014)", status, 401, body)

    password = NEW_PASSWORD if reset_token else PASSWORD

    # --- 5. Session listing and revoke (US4) ---
    a, b = Session("a"), Session("b")
    a.post("/auth/login", {"email": email, "password": password})
    b.post("/auth/login", {"email": email, "password": password})
    status, body, _ = a.get("/auth/sessions")
    listed = body if isinstance(body, list) else (body or {}).get("sessions", [])
    report.check("both devices are listed", len(listed) == 2, f"sessions={listed!r}")
    other = next((s for s in listed if not s.get("is_current")), None)
    if other is None:
        report.skip("revoke another session", "listing did not expose a non-current session")
    else:
        status, body, _ = a.delete(f"/auth/sessions/{other['id']}")
        report.expect_status("revoking the other session returns 200/204", status, (200, 204), body)
        status, body, _ = b.get("/auth/sessions")
        report.expect_status("revoked device is locked out", status, 401, body)
        status, body, _ = a.get("/auth/sessions")
        report.expect_status("revoking device stays authenticated", status, 200, body)

    # --- 6. Rate limiting (FR-018) ---
    limiter_email = f"rl-{suffix}@example.com"
    anon.post("/auth/register", {"email": limiter_email, "password": PASSWORD})
    codes = [
        anon.post("/auth/login", {"email": limiter_email, "password": "wrong"})[0]
        for _ in range(6)
    ]
    report.check(
        "repeated bad logins end in 429, not endless 401s",
        codes[-1] == 429,
        f"status sequence={codes}",
    )

    # --- 7. i18n (SC-005), probed before the rate limiter trips ---
    _, pt_body, _ = anon.post(
        "/auth/login", {"email": email, "password": "wrong"}, headers={"Accept-Language": "pt-BR"}
    )
    _, en_body, _ = anon.post(
        "/auth/login", {"email": email, "password": "wrong"}, headers={"Accept-Language": "en-US"}
    )
    report.check(
        "error copy is localized per Accept-Language",
        _message(pt_body) != _message(en_body) and _message(pt_body) and _message(en_body),
        f"pt-BR={_message(pt_body)!r} en-US={_message(en_body)!r}",
    )

    return report, {"email": email, "password": password, "user_id": user_id, "session": a}


def _shape(body) -> object:
    """Response shape without values, for enumeration comparisons."""
    if isinstance(body, dict):
        return {key: _shape(value) for key, value in sorted(body.items())}
    if isinstance(body, list):
        return [_shape(item) for item in body[:1]]
    return type(body).__name__


def _message(body) -> str:
    """Human-readable prose in the response, if any. A nested error object is not prose."""
    if not isinstance(body, dict):
        return ""
    detail = body.get("detail", body)
    if isinstance(detail, str):
        return detail
    if isinstance(detail, dict):
        error = detail.get("error")
        if isinstance(error, dict) and isinstance(error.get("message"), str):
            return error["message"]
        if isinstance(detail.get("message"), str):
            return detail["message"]
    return ""


def _code(body) -> str:
    if isinstance(body, dict):
        detail = body.get("detail", body)
        if isinstance(detail, dict):
            error = detail.get("error")
            if isinstance(error, dict):
                return str(error.get("code", ""))
    return ""
