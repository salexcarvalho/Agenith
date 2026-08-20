from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", case_sensitive=True)

    AGENITH_ENV: str = "development"
    DATABASE_URL: str
    REDIS_URL: str
    RUSTFS_ENDPOINT: str
    RUSTFS_BUCKET: str
    RUSTFS_ACCESS_KEY: str
    RUSTFS_SECRET_KEY: str

    SMTP_HOST: str
    SMTP_PORT: int
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str
    SMTP_USE_TLS: bool = True

    SESSION_COOKIE_NAME: str = "agenith_session"
    SESSION_IDLE_TIMEOUT_SECONDS: int = 24 * 60 * 60
    SESSION_COOKIE_SECURE: bool = True

    STORAGE_PRESIGNED_URL_TTL_SECONDS: int = 300

    # Feature 036 — Google social login (OIDC). Empty = feature disabled (503).
    GOOGLE_OAUTH_CLIENT_ID: str = ""
    GOOGLE_OAUTH_CLIENT_SECRET: str = ""
    GOOGLE_OAUTH_REDIRECT_URL: str = ""

    STORAGE_MAX_UPLOAD_SIZE_BYTES: int = 26_214_400
    STORAGE_ALLOWED_CONTENT_TYPES: str = (
        "image/png,image/jpeg,image/gif,image/webp,application/pdf,text/plain,"
        "application/zip,application/msword,"
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document,"
        "application/vnd.ms-excel,"
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    AI_CREDENTIAL_ENCRYPTION_KEY: str

    # Optional local-dev convenience (feature 028): if both are set, the API creates this
    # user at startup (already email-verified, so no mailpit round-trip). Idempotent — the
    # account is only created once; the password is never rewritten afterwards, so a stale
    # value here cannot silently reset someone's credentials. Leave empty in staging/prod.
    BOOTSTRAP_ADMIN_EMAIL: str = ""
    BOOTSTRAP_ADMIN_PASSWORD: str = ""

    # Apprise push notification adapter (feature 020, research.md Decision 1). Empty by default —
    # a missing/blank URL means push sends fail closed (no vendor credentials to leak, FR-009)
    # rather than the app refusing to start. `{token}` is substituted with each device's push
    # token at send time.
    APPRISE_PUSH_URL: str = ""

    # OpenTelemetry OTLP export target (feature 021, contracts/observability-contracts.md). Empty
    # by default — instrumentation stays active either way (FR-004); only the export attempt is
    # conditional, and even when set, an unreachable endpoint never blocks a request (FR-006/FR-011,
    # research.md Decision 1: BatchSpanProcessor exports on a background thread).
    OTEL_EXPORTER_ENDPOINT: str = ""

    @property
    def storage_allowed_content_types(self) -> frozenset[str]:
        return frozenset(t.strip() for t in self.STORAGE_ALLOWED_CONTENT_TYPES.split(",") if t.strip())

    @field_validator("RUSTFS_ENDPOINT")
    @classmethod
    def _rustfs_endpoint_must_be_http(cls, value: str) -> str:
        if not value.startswith(("http://", "https://")):
            raise ValueError("RUSTFS_ENDPOINT must start with http:// or https://")
        return value


def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
