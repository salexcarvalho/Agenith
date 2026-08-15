"""Code-defined (event_type, language) -> email template registry (feature 017, FR-005/FR-016,
research.md Decision 3). No database table — mirrors 010's `provider_registry.py`/012's
`catalog.py` precedent. Plain `str.format()` rendering, no templating-engine dependency
(research.md Decision 4).
"""
from __future__ import annotations

DEFAULT_LANGUAGE = "en-US"

SECURITY_SENSITIVE_EVENT_TYPES = frozenset({"password_reset_requested", "email_verification_requested"})

_TEMPLATES: dict[tuple[str, str], dict[str, str]] = {
    ("password_reset_requested", "en-US"): {
        "subject": "Reset your Agenith password",
        "body": "Use this code to reset your password: {token}",
    },
    ("password_reset_requested", "pt-BR"): {
        "subject": "Redefina sua senha do Agenith",
        "body": "Use este código para redefinir sua senha: {token}",
    },
    ("email_verification_requested", "en-US"): {
        "subject": "Verify your Agenith account",
        "body": "Use this code to verify your account: {token}",
    },
    ("email_verification_requested", "pt-BR"): {
        "subject": "Verifique sua conta Agenith",
        "body": "Use este código para verificar sua conta: {token}",
    },
    ("invitation_pending_approval", "en-US"): {
        "subject": "An invitation needs your approval",
        "body": "{inviter_name} invited {invitee_email} to a Project you manage. Review it in Agenith.",
    },
    ("invitation_pending_approval", "pt-BR"): {
        "subject": "Um convite precisa da sua aprovação",
        "body": "{inviter_name} convidou {invitee_email} para um Projeto que você gerencia. Revise no Agenith.",
    },
    ("invitation_approved", "en-US"): {
        "subject": "Your invitation was approved",
        "body": "Your invitation to join the Project has been approved.",
    },
    ("invitation_approved", "pt-BR"): {
        "subject": "Seu convite foi aprovado",
        "body": "Seu convite para participar do Projeto foi aprovado.",
    },
    ("approval_request_created", "en-US"): {
        "subject": "An action needs your approval",
        "body": "A {risk_class} action in your Project requires your approval in Agenith.",
    },
    ("approval_request_created", "pt-BR"): {
        "subject": "Uma ação precisa da sua aprovação",
        "body": "Uma ação de risco {risk_class} no seu Projeto precisa da sua aprovação no Agenith.",
    },
}


class _SafeDict(dict):
    """A missing placeholder renders as an empty string rather than raising — a caller that
    forgets a template variable must never crash email delivery (FR-007 still holds either way,
    since the Notification row is already written before this ever runs, but a clean degraded
    render is better than an unhandled exception on the delivery path)."""

    def __missing__(self, key: str) -> str:
        return ""


def render(event_type: str, language: str, context: dict) -> tuple[str, str]:
    """Renders (subject, body). Falls back to DEFAULT_LANGUAGE when `language` has no entry for
    this event_type (FR-005/FR-016) — the default language itself is expected complete.
    """
    template = _TEMPLATES.get((event_type, language)) or _TEMPLATES[(event_type, DEFAULT_LANGUAGE)]
    safe_context = _SafeDict(context)
    return template["subject"].format_map(safe_context), template["body"].format_map(safe_context)


def known_event_types() -> set[str]:
    return {event_type for event_type, _ in _TEMPLATES}
