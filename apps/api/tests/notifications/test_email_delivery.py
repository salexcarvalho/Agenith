from tests.tenancy_conftest_shared import register_and_login


class TestEmailDelivery:
    def test_security_sensitive_event_emails_in_recipient_language(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-email-ptbr@example.com")
        client.put("/users/me/preferences", json={"locale": "pt-BR"})

        client.post("/auth/password-reset/request", json={"email": "notif-email-ptbr@example.com"})

        assert len(sent_emails) == 1
        assert "Redefina sua senha" in sent_emails[0]["subject"]

    def test_no_preference_uses_default_language(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-email-default@example.com")

        client.post("/auth/password-reset/request", json={"email": "notif-email-default@example.com"})

        assert len(sent_emails) == 1
        assert "Reset your Agenith password" in sent_emails[0]["subject"]
