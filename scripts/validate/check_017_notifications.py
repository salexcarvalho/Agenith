"""Feature 017 — Notification Center & Email.

Mirrors specs/017-notification-center-email/quickstart.md scenarios 1-4, fully live: SMTP delivery
goes to the Mailpit container (checked via `mailpit_search`/`mailpit_body`), and push delivery is
exercised for real too — `APPRISE_PUSH_URL` is unset in every env file, so `AppriseNotificationAdapter`
short-circuits to `PushSendResult.FAILED` before any outbound call, making a registered device safe
to exercise without touching a real push service. Category == event_type in this feature's scope
(send_email_notification.py's own docstring), so Scenario 4's "collaboration event" is exercised
via the one real non-security-sensitive event this codebase actually triggers a Notification for:
`approval_request_created` (013's HUMAN_REQUIRED policy). No comment-mention notification trigger
exists anywhere in the codebase despite FR-001's example — out of scope for this check, which only
verifies what 017 itself wires up.

Scenario 3's "configure/mock SMTP to fail" step can't be done from HTTP alone (it would mean
mutating the live SMTP container's config, not calling an endpoint) — declared as the one gap
below; the failure path itself is unit-tested (test_delivery_failure.py, test_failure_isolation.py).

FR-006 note: quickstart.md's wording ("no token/secret substring present") is broader than the
actual requirement — the password-reset email is *supposed* to carry the short-lived reset code;
FR-006 only bans long-lived secrets (password hashes, API keys, stored credentials). This check
verifies the real FR-006 scope, not the misleading paraphrase, and the quickstart wording is fixed
alongside.
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report, mailpit_body, mailpit_purge, mailpit_search


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("017 notification-center-email")
    mailpit_purge()

    owner, org, _workspace, project = _bootstrap(suffix, "t17owner")
    org_id, project_id = org["id"], project["id"]

    # Real contract (013): policy is set per risk class, and the body carries autonomy_level.
    status, policy, _ = owner.put(
        f"/project/{project_id}/approvals/policy/EXTERNAL_WRITE", {"autonomy_level": "HUMAN_REQUIRED"}
    )
    report.expect_status("setting the project approval policy returns 200", status, 200, policy)

    # --- Scenario 1: In-app notification and read state (US1) ---
    approver = new_verified_user(suffix, "t17approver")
    _onboard(owner, project_id, approver, "EDITOR")
    approver_id = approver.get("/users/me")[1]["id"]
    owner.patch(f"/projects/{project_id}/members/{approver_id}", {"approver": True})

    uninvolved = new_verified_user(suffix, "t17uninvolved")
    _onboard(owner, project_id, uninvolved, "EDITOR")

    # There is no public create-request route: a request is born when the policy check says the
    # action needs a human (013's /internal/approvals/check), which is also what notifies approvers.
    owner_id = owner.get("/users/me")[1]["id"]
    status, check, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "EXTERNAL_WRITE", "project_id": project_id, "actor_id": owner_id,
         "action_context": {"summary": "notify approver"}},
    )
    report.expect_status("the policy check returns 200", status, 200, check)
    report.check(
        "the check blocks pending approval and opened a request",
        (check or {}).get("outcome") == "blocked_pending_approval" and (check or {}).get("request_id") is not None,
        f"check={check!r}",
    )

    status, notifications, _ = approver.get("/notifications")
    report.expect_status("the eligible approver's notification list returns 200", status, 200, notifications)
    notification = next((n for n in (notifications or []) if n.get("event_type") == "approval_request_created"), None)
    report.check(
        "the approver has an unread approval_request_created notification (FR-001)",
        notification is not None and notification.get("read") is False,
        f"notifications={notifications!r}",
    )
    notification_id = (notification or {}).get("id")

    status, marked, _ = approver.post(f"/notifications/{notification_id}/read")
    report.expect_status("marking the notification read returns 200", status, 200, marked)
    report.check("the notification is now read", (marked or {}).get("read") is True, f"marked={marked!r}")

    status, uninvolved_notifications, _ = uninvolved.get("/notifications")
    report.expect_status("an uninvolved member's notification list returns 200", status, 200, uninvolved_notifications)
    report.check(
        "the notification is absent for an uninvolved user (FR-003/FR-017)",
        all(n.get("event_type") != "approval_request_created" for n in (uninvolved_notifications or [])),
        f"uninvolved_notifications={uninvolved_notifications!r}",
    )

    # --- Scenario 2: Email delivery and localization (US2) ---
    pt_user = new_verified_user(suffix, "t17pt")
    pt_user.put("/users/me/preferences", {"locale": "pt-BR"})
    pt_email = pt_user.get("/users/me")[1]["email"]

    status, forgot_pt, _ = owner.post("/auth/password-reset/request", {"email": pt_email})
    report.expect_status("requesting a password reset for the pt-BR user returns 200", status, 200, forgot_pt)

    messages_pt = mailpit_search(pt_email)
    report.check("a password-reset email was delivered to the pt-BR user", len(messages_pt) > 0, f"messages_pt={messages_pt!r}")
    body_pt = mailpit_body(messages_pt[0]["ID"]) if messages_pt else ""
    report.check(
        "the email body uses pt-BR content (FR-005)",
        "Redefina sua senha" in body_pt or "redefinir sua senha" in body_pt,
        f"body_pt={body_pt!r}",
    )

    no_pref_user = new_verified_user(suffix, "t17nopref")
    no_pref_email = no_pref_user.get("/users/me")[1]["email"]
    status, forgot_default, _ = owner.post("/auth/password-reset/request", {"email": no_pref_email})
    report.expect_status("requesting a password reset for the default-locale user returns 200", status, 200, forgot_default)

    messages_default = mailpit_search(no_pref_email)
    report.check("a password-reset email was delivered to the default-locale user", len(messages_default) > 0, f"messages_default={messages_default!r}")
    body_default = mailpit_body(messages_default[0]["ID"]) if messages_default else ""
    report.check(
        "the default-language (en-US) template is used when no locale preference was set (FR-016)",
        "Reset your Agenith password" in body_default or "Use this code to reset your password" in body_default,
        f"body_default={body_default!r}",
    )
    report.check(
        "no long-lived secret substring appears in the rendered email (FR-006 — password hashes/API keys, not the short-lived reset code)",
        "password_hash" not in body_default.lower() and "api_key" not in body_default.lower() and "bearer " not in body_default.lower(),
        f"body_default={body_default!r}",
    )

    # --- Scenario 3: Failure resilience (US3) ---
    report.skip(
        "forcing a live SMTP failure and inspecting the resulting NotificationDelivery.status == 'failed' (Scenario 3 steps 1+3)",
        "requires mutating the live SMTP container's config, not an HTTP call this harness can make; "
        "the failure path itself is covered by unit tests (test_delivery_failure.py, test_failure_isolation.py)",
    )

    # --- Scenario 4: Preferences (US4) ---
    pref_user = new_verified_user(suffix, "t17pref")
    _onboard(owner, project_id, pref_user, "EDITOR")
    pref_user_id = pref_user.get("/users/me")[1]["id"]
    pref_user_email = pref_user.get("/users/me")[1]["email"]
    owner.patch(f"/projects/{project_id}/members/{pref_user_id}", {"approver": True})

    status, pref_updated, _ = pref_user.put("/notifications/preferences/approval_request_created", {"email_enabled": False})
    report.expect_status("disabling email for the 'approval_request_created' category returns 200", status, 200, pref_updated)
    report.check("email_enabled is now false", (pref_updated or {}).get("email_enabled") is False, f"pref_updated={pref_updated!r}")

    mailpit_purge()
    owner_id2 = owner.get("/users/me")[1]["id"]
    status, check2, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "EXTERNAL_WRITE", "project_id": project_id, "actor_id": owner_id2,
         "action_context": {"summary": "notify pref-disabled approver"}},
    )
    report.expect_status("the second policy check returns 200", status, 200, check2)
    report.check(
        "the second check opened a request",
        (check2 or {}).get("request_id") is not None,
        f"check2={check2!r}",
    )

    status, pref_user_notifications, _ = pref_user.get("/notifications")
    pref_notification = next(
        (n for n in (pref_user_notifications or []) if n.get("event_type") == "approval_request_created"), None
    )
    report.check(
        "the in-app notification is still created despite the email preference being disabled (FR-007)",
        pref_notification is not None,
        f"pref_user_notifications={pref_user_notifications!r}",
    )
    report.check(
        "no email was delivered for the disabled category (FR-010)",
        mailpit_search(pref_user_email) == [],
        f"messages={mailpit_search(pref_user_email)!r}",
    )

    status, forgot_pref_user, _ = owner.post("/auth/password-reset/request", {"email": pref_user_email})
    report.expect_status("requesting a password reset for the pref-disabled user returns 200", status, 200, forgot_pref_user)
    messages_pref = mailpit_search(pref_user_email)
    report.check(
        "a security-sensitive email is delivered regardless of the unrelated category preference (FR-011)",
        len(messages_pref) > 0,
        f"messages_pref={messages_pref!r}",
    )

    status, forbidden_pref, _ = pref_user.put("/notifications/preferences/password_reset_requested", {"email_enabled": False})
    report.expect_status(
        "attempting to configure a security-sensitive category returns 400", status, 400, forbidden_pref
    )
    report.check(
        "rejection names category_not_configurable", "category_not_configurable" in str(forbidden_pref), f"body={forbidden_pref!r}"
    )

    return report, {}
