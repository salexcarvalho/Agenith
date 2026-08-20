"""Feature 036 — PKCE/state helper unit tests (T004)."""
import base64
import hashlib

from agenith.identity.domain.oidc import (
    code_challenge_s256,
    generate_code_verifier,
    generate_state,
)


class TestOidcHelpers:
    def test_state_and_verifier_are_unique_and_opaque(self):
        assert generate_state() != generate_state()
        verifier = generate_code_verifier()
        assert len(verifier) >= 43  # RFC 7636 minimum
        assert verifier != generate_code_verifier()

    def test_code_challenge_is_rfc7636_s256(self):
        verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
        expected = base64.urlsafe_b64encode(
            hashlib.sha256(verifier.encode()).digest()
        ).rstrip(b"=").decode()
        assert code_challenge_s256(verifier) == expected
        assert "=" not in code_challenge_s256(verifier)
