import pytest
from pydantic import ValidationError

from app.config import AppEnv, AuthMode
from tests.conftest import make_settings

STRONG_SECRET = "s" * 40


def test_local_settings_are_valid() -> None:
    settings = make_settings()

    assert settings.app_env is AppEnv.LOCAL
    assert settings.auth_mode is AuthMode.DEV
    assert settings.is_local


@pytest.mark.parametrize("app_env", ["dev", "prod"])
def test_dev_auth_refused_outside_local(app_env: str) -> None:
    with pytest.raises(ValidationError, match="AUTH_MODE=dev"):
        make_settings(app_env=app_env, auth_mode="dev", session_secret=STRONG_SECRET)


@pytest.mark.parametrize("secret", ["change-me", "short", "local-dev-only-secret"])
def test_weak_session_secret_refused_outside_local(secret: str) -> None:
    with pytest.raises(ValidationError, match="SESSION_SECRET"):
        make_settings(app_env="prod", auth_mode="cognito", session_secret=secret)


def test_cognito_with_strong_secret_is_valid_in_prod() -> None:
    settings = make_settings(app_env="prod", auth_mode="cognito", session_secret=STRONG_SECRET)

    assert not settings.is_local


@pytest.mark.parametrize(
    "missing", ["app_env", "database_url", "auth_mode", "session_secret", "base_url"]
)
def test_every_setting_is_required(missing: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import Settings

    monkeypatch.delenv(missing.upper(), raising=False)
    values = {
        "app_env": "local",
        "database_url": "postgresql+psycopg://a:b@localhost/c",
        "auth_mode": "dev",
        "session_secret": "x",
        "base_url": "http://localhost:8000",
    }
    del values[missing]

    with pytest.raises(ValidationError, match=missing):
        Settings(_env_file=None, **values)  # type: ignore[arg-type]


def test_session_secret_is_not_leaked_in_repr() -> None:
    settings = make_settings(session_secret="super-secret-value")

    assert "super-secret-value" not in repr(settings)


def test_get_settings_reads_environment_and_is_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    from app import config

    env = {
        "APP_ENV": "local",
        "DATABASE_URL": "postgresql+psycopg://a:b@localhost/c",
        "AUTH_MODE": "dev",
        "SESSION_SECRET": "x",
        "BASE_URL": "http://localhost:8000",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    # Do not read the developer's real .env during tests.
    monkeypatch.setitem(config.Settings.model_config, "env_file", None)
    config.get_settings.cache_clear()
    try:
        first = config.get_settings()

        assert first.app_env is AppEnv.LOCAL
        assert config.get_settings() is first
    finally:
        config.get_settings.cache_clear()


def test_invalid_database_url_refused() -> None:
    with pytest.raises(ValidationError):
        make_settings(database_url="mysql://a:b@localhost/c")
