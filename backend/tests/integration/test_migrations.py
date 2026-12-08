from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.config import get_settings

ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"


@pytest.fixture
def alembic_config(database_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[Config]:
    """Alembic config whose env.py reads the throwaway database from the app settings."""
    env = {
        "APP_ENV": "local",
        "AUTH_MODE": "dev",
        "SESSION_SECRET": "test-secret",
        "BASE_URL": "http://testserver",
        "DATABASE_URL": database_url,
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()
    config = Config(ALEMBIC_INI)
    config.attributes["configure_logger"] = False
    try:
        yield config
    finally:
        get_settings.cache_clear()


def test_database_is_reachable(database_url: str) -> None:
    engine = create_engine(database_url)
    try:
        with engine.connect() as conn:
            assert conn.execute(text("select 1")).scalar_one() == 1
    finally:
        engine.dispose()


def test_migrations_upgrade_and_downgrade(alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
