"""Application settings, read from environment variables (and the repo-root .env locally)."""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Self

from pydantic import AnyHttpUrl, PostgresDsn, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> repo root. Absent inside the Docker image, which is fine.
_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

_PLACEHOLDER_SECRETS = {"change-me", "changeme", "secret", "local-dev-only-secret"}
_MIN_SECRET_LENGTH = 32


class AppEnv(StrEnum):
    LOCAL = "local"
    DEV = "dev"
    PROD = "prod"


class AuthMode(StrEnum):
    DEV = "dev"
    COGNITO = "cognito"


class Settings(BaseSettings):
    """All fields are required: a missing variable fails at startup instead of
    silently falling back to an unsafe default."""

    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: AppEnv
    database_url: PostgresDsn
    auth_mode: AuthMode
    session_secret: SecretStr
    base_url: AnyHttpUrl

    @property
    def is_local(self) -> bool:
        return self.app_env is AppEnv.LOCAL

    @model_validator(mode="after")
    def _check_safety(self) -> Self:
        if self.auth_mode is AuthMode.DEV and not self.is_local:
            raise ValueError("AUTH_MODE=dev is only allowed when APP_ENV=local")
        if not self.is_local:
            secret = self.session_secret.get_secret_value()
            if len(secret) < _MIN_SECRET_LENGTH or secret.lower() in _PLACEHOLDER_SECRETS:
                raise ValueError(
                    f"SESSION_SECRET must be a random value of at least "
                    f"{_MIN_SECRET_LENGTH} characters outside local"
                )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
