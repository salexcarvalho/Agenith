"""Feature 036 — Google social login (T007). Provider stubbed via google_oidc.build_http_client."""
import httpx

GOOGLE_SUB = "google-sub-1"


def _mock_google(monkeypatch, email="social@example.com", email_verified=True, sub=GOOGLE_SUB,
                 token_status=200, userinfo_status=200):
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "oauth2.googleapis.com/token" in url:
            if token_status != 200:
                return httpx.Response(token_status, json={"error": "invalid_grant"})
            return httpx.Response(200, json={"access_token": "at-123", "id_token": "unused"})
        if "userinfo" in url:
            if userinfo_status != 200:
                return httpx.Response(userinfo_status, json={})
            return httpx.Response(200, json={"sub": sub, "email": email, "email_verified": email_verified})
        return httpx.Response(404)

    monkeypatch.setattr(
        "agenith.identity.infrastructure.google_oidc.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )


def _configure(monkeypatch):
    from agenith.identity.api.dependencies import _settings

    monkeypatch.setattr(_settings, "GOOGLE_OAUTH_CLIENT_ID", "cid")
    monkeypatch.setattr(_settings, "GOOGLE_OAUTH_CLIENT_SECRET", "csecret")
    monkeypatch.setattr(_settings, "GOOGLE_OAUTH_REDIRECT_URL", "http://localhost/auth/google/callback")


def _start(client):
    resp = client.post("/auth/google/start")
    assert resp.status_code == 200, resp.text
    url = resp.json()["authorization_url"]
    state = url.split("state=")[1].split("&")[0]
    return state


class TestGoogleSocialLogin:
    def test_unconfigured_returns_503(self, client):
        assert client.post("/auth/google/start").status_code == 503
        assert client.post(
            "/auth/google/callback", json={"state": "x", "code": "y"}
        ).status_code == 503

    def test_start_returns_google_url_with_pkce(self, client, monkeypatch):
        _configure(monkeypatch)
        resp = client.post("/auth/google/start")
        url = resp.json()["authorization_url"]
        assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
        assert "code_challenge_method=S256" in url and "state=" in url

    def test_new_account_created_verified_and_session_opened(self, client, monkeypatch):
        _configure(monkeypatch)
        _mock_google(monkeypatch)
        state = _start(client)
        resp = client.post("/auth/google/callback", json={"state": state, "code": "code-1"})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["outcome"] == "created"
        assert body["session_token"] and body["csrf_token"]
        # session works
        me = client.get("/users/me", headers={"X-CSRF-Token": body["csrf_token"]})
        assert me.status_code == 200
        assert me.json()["email"] == "social@example.com"

    def test_existing_verified_email_links_no_duplicate(self, client, monkeypatch, sent_emails):
        client.post("/auth/register", json={"email": "linked@example.com", "password": "Password123!"})
        client.post("/auth/verify-email", json={"token": sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()})
        _configure(monkeypatch)
        _mock_google(monkeypatch, email="linked@example.com")
        state = _start(client)
        resp = client.post("/auth/google/callback", json={"state": state, "code": "code-2"})
        assert resp.status_code == 200, resp.text
        assert resp.json()["outcome"] == "linked"

        # second login via the same identity is a plain return, same account
        state = _start(client)
        again = client.post("/auth/google/callback", json={"state": state, "code": "code-3"})
        assert again.json()["outcome"] == "returning"

    def test_unverified_google_email_rejected(self, client, monkeypatch):
        _configure(monkeypatch)
        _mock_google(monkeypatch, email_verified=False)
        state = _start(client)
        resp = client.post("/auth/google/callback", json={"state": state, "code": "c"})
        assert resp.status_code == 403
        assert resp.json()["detail"]["error"]["code"] == "email_not_verified"

    def test_unverified_local_email_blocks_linking(self, client, monkeypatch, sent_emails):
        client.post("/auth/register", json={"email": "pending@example.com", "password": "Password123!"})
        _configure(monkeypatch)
        _mock_google(monkeypatch, email="pending@example.com")
        state = _start(client)
        resp = client.post("/auth/google/callback", json={"state": state, "code": "c"})
        assert resp.status_code == 403

    def test_invalid_and_replayed_state_rejected(self, client, monkeypatch):
        _configure(monkeypatch)
        _mock_google(monkeypatch)
        unknown = client.post("/auth/google/callback", json={"state": "nope", "code": "c"})
        assert unknown.status_code == 400
        assert unknown.json()["detail"]["error"]["code"] == "invalid_state"

        state = _start(client)
        first = client.post("/auth/google/callback", json={"state": state, "code": "c"})
        assert first.status_code == 200
        replay = client.post("/auth/google/callback", json={"state": state, "code": "c"})
        assert replay.status_code == 400

    def test_provider_failure_returns_502_no_effects(self, client, monkeypatch):
        _configure(monkeypatch)
        _mock_google(monkeypatch, token_status=400)
        state = _start(client)
        resp = client.post("/auth/google/callback", json={"state": state, "code": "bad"})
        assert resp.status_code == 502
        assert resp.json()["detail"]["error"]["code"] == "provider_error"

    def test_password_login_on_social_account_fails_plainly(self, client, monkeypatch):
        _configure(monkeypatch)
        _mock_google(monkeypatch, email="nopass@example.com", sub="google-sub-2")
        state = _start(client)
        assert client.post("/auth/google/callback", json={"state": state, "code": "c"}).status_code == 200
        resp = client.post("/auth/login", json={"email": "nopass@example.com", "password": "Whatever123!"})
        assert resp.status_code == 401
        assert resp.json()["detail"]["error"]["code"] == "invalid_credentials"
