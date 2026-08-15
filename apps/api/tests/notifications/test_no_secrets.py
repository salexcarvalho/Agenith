"""Scans every template for long-lived-secret-shaped substrings (feature 017, T012, FR-006,
CHK002). A single-use reset/verification token is expected to appear (that's the entire point of
those two emails) and must NOT be flagged as a "secret" in this test's sense — this test guards
against something ELSE (a password, API key, or similar durable credential) ever being embedded in
a template.
"""
import re

from agenith.notifications.domain.templates import _TEMPLATES

_SUSPICIOUS_PATTERNS = [
    # A literal secret VALUE following "password:"/"password=" — but NOT when what follows is a
    # template placeholder ({token}), since a template legitimately talks ABOUT resetting a
    # password ("...your password: {token}") without embedding an actual password value.
    re.compile(r"password\s*[:=]\s*(?!\{)\S", re.IGNORECASE),
    re.compile(r"\bsk-[A-Za-z0-9]{16,}"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}"),
]


class TestNoSecrets:
    def test_no_template_contains_a_long_lived_secret_pattern(self):
        for (event_type, language), template in _TEMPLATES.items():
            for field in ("subject", "body"):
                text = template[field]
                for pattern in _SUSPICIOUS_PATTERNS:
                    assert not pattern.search(text), f"{event_type}/{language}/{field} matched {pattern.pattern}"

    def test_single_use_token_placeholder_is_not_flagged_as_a_secret(self):
        # The {token} placeholder itself is expected in the two security-sensitive templates —
        # confirming its presence isn't accidentally caught by the suspicious-pattern scan above.
        for language in ("en-US", "pt-BR"):
            body = _TEMPLATES[("password_reset_requested", language)]["body"]
            assert "{token}" in body
            for pattern in _SUSPICIOUS_PATTERNS:
                assert not pattern.search(body)
