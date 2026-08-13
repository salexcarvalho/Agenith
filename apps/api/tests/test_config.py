import pytest
from pydantic import ValidationError

REQUIRED_VARS = [
    "DATABASE_URL",
    "REDIS_URL",
    "RUSTFS_ENDPOINT",
    "RUSTFS_BUCKET",
    "RUSTFS_ACCESS_KEY",
    "RUSTFS_SECRET_KEY",
]


def _full_env() -> dict[str, str]:
    return {
        "DATABASE_URL": "postgresql+psycopg://x:x@localhost/x",
        "REDIS_URL": "redis://localhost",
        "RUSTFS_ENDPOINT": "http://localhost:9000",
        "RUSTFS_BUCKET": "x",
        "RUSTFS_ACCESS_KEY": "x",
        "RUSTFS_SECRET_KEY": "x",
    }


@pytest.mark.parametrize("missing_var", REQUIRED_VARS)
def test_settings_raises_when_required_var_missing(monkeypatch: pytest.MonkeyPatch, missing_var: str) -> None:
    from agenith.config import Settings

    env = _full_env()
    del env[missing_var]
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv(missing_var, raising=False)
    for leftover in REQUIRED_VARS:
        if leftover not in env:
            monkeypatch.delenv(leftover, raising=False)

    with pytest.raises(ValidationError) as exc_info:
        Settings()  # type: ignore[call-arg]

    assert missing_var in str(exc_info.value)


def test_settings_succeeds_when_all_required_vars_present(monkeypatch: pytest.MonkeyPatch) -> None:
    from agenith.config import Settings

    for key, value in _full_env().items():
        monkeypatch.setenv(key, value)

    settings = Settings()  # type: ignore[call-arg]
    assert settings.DATABASE_URL == _full_env()["DATABASE_URL"]


def test_settings_rejects_non_http_rustfs_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    from agenith.config import Settings

    env = _full_env()
    env["RUSTFS_ENDPOINT"] = "ftp://localhost:9000"
    for key, value in env.items():
        monkeypatch.setenv(key, value)

    with pytest.raises(ValidationError) as exc_info:
        Settings()  # type: ignore[call-arg]

    assert "RUSTFS_ENDPOINT" in str(exc_info.value)
