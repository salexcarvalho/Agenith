"""A stored 010 AI credential never appears raw in telemetry — only an ID reference (feature 021,
FR-009, SC-003)."""
from agenith.observability.redaction import is_sensitive_key, redact_attributes


class TestRedactionCredentials:
    def test_credential_value_key_is_redacted(self):
        attrs = redact_attributes({"credential_id": "cred-123", "api_key": "sk-real-secret-value"})
        assert attrs["credential_id"] == "cred-123"  # an ID reference is fine (FR-009)
        assert attrs["api_key"] == "***redacted***"

    def test_encrypted_credential_blob_key_is_redacted(self):
        attrs = redact_attributes({"encrypted_credential": "gAAAAA...opaque-ciphertext..."})
        assert attrs["encrypted_credential"] == "***redacted***"

    def test_is_sensitive_key_flags_credential_shaped_keys(self):
        assert is_sensitive_key("api_key")
        assert is_sensitive_key("provider_credential")
        assert not is_sensitive_key("credential_id")  # an ID, not the secret itself
