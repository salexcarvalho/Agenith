"""An exception raised while handling credential/token/content data produces a sanitized log
entry, never a raw exception message (feature 021, FR-009, CHK004)."""
from agenith.observability.redaction import sanitize_exception_message


class TestRedactionExceptions:
    def test_sanitized_message_never_echoes_the_original_exception_text(self):
        raw = "Failed to decrypt credential with key=sk-real-secret-abc123"
        sanitized = sanitize_exception_message(raw)
        assert "sk-real-secret-abc123" not in sanitized
        assert raw != sanitized

    def test_sanitized_message_is_generic_and_stable(self):
        assert sanitize_exception_message("anything at all") == sanitize_exception_message("something else entirely")
