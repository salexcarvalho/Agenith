"""Project content (an Idea's body, a Task's description) never appears in telemetry — only the
entity ID (feature 021, FR-009, CHK003)."""
from agenith.observability.redaction import is_sensitive_key, redact_attributes


class TestRedactionContent:
    def test_idea_body_content_is_redacted_but_entity_id_is_kept(self):
        attrs = redact_attributes({"entity_id": "idea-123", "description": "This idea's full confidential text."})
        assert attrs["entity_id"] == "idea-123"
        assert attrs["description"] == "***redacted***"

    def test_task_description_and_comment_body_are_redacted(self):
        attrs = redact_attributes({"body": "A comment with sensitive project detail.", "content": "file contents here"})
        assert attrs["body"] == "***redacted***"
        assert attrs["content"] == "***redacted***"

    def test_content_type_header_field_is_not_confused_with_body_content(self):
        # "content_type" contains the "content" fragment but is an exempt, non-body field.
        assert not is_sensitive_key("content_type")
