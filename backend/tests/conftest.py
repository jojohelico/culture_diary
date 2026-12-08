from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

LOCAL_SETTINGS: dict[str, Any] = {
    "app_env": "local",
    "database_url": "postgresql+psycopg://test:test@localhost:5432/test",
    "auth_mode": "dev",
    "session_secret": "test-secret",
    "base_url": "http://testserver",
}


def make_settings(**overrides: Any) -> Settings:
    """Build settings from explicit values only, ignoring the developer's .env."""
    return Settings(_env_file=None, **{**LOCAL_SETTINGS, **overrides})


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as c:
        yield c
