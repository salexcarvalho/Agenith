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

    @field_validator("RUSTFS_ENDPOINT")
    @classmethod
    def _rustfs_endpoint_must_be_http(cls, value: str) -> str:
        if not value.startswith(("http://", "https://")):
            raise ValueError("RUSTFS_ENDPOINT must start with http:// or https://")
        return value


def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
