from agenith.notifications.domain.templates import DEFAULT_LANGUAGE, known_event_types, render


class TestTemplates:
    def test_every_event_type_has_pt_br_and_en_us(self):
        for event_type in known_event_types():
            for language in ("en-US", "pt-BR"):
                subject, body = render(event_type, language, _context_for(event_type))
                assert subject
                assert body

    def test_missing_language_falls_back_to_default(self):
        event_type = next(iter(known_event_types()))
        subject_default, body_default = render(event_type, DEFAULT_LANGUAGE, _context_for(event_type))
        subject_missing, body_missing = render(event_type, "fr-FR", _context_for(event_type))
        assert subject_missing == subject_default
        assert body_missing == body_default


def _context_for(event_type: str) -> dict:
    return {
        "token": "abc123",
        "inviter_name": "Alice",
        "invitee_email": "bob@example.com",
        "risk_class": "EXTERNAL_WRITE",
    }
