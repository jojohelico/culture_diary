"""Integration tests run against a real PostgreSQL server.

Each test session creates a throwaway database and drops it at the end, so pointing at
the local dev server is safe. Server URL: TEST_DATABASE_URL, else the app's DATABASE_URL.
Without a reachable server the tests are skipped locally but FAIL in CI.
"""

import os
import uuid
from collections.abc import Iterator

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError


def _unavailable(reason: str) -> None:
    if os.environ.get("CI"):
        pytest.fail(f"PostgreSQL required in CI: {reason}")
    pytest.skip(f"PostgreSQL not available: {reason}")


_KNOWN_CAUSES = {
    "password authentication failed": "wrong user or password",
    "does not exist": "user or database does not exist",
    "connection refused": "nothing listening (is the db container running?)",
    "timeout": "connection timed out",
}


def _cause(exc: OperationalError) -> str:
    """Short reason that never echoes credentials."""
    message = str(exc.orig).lower()
    return next((cause for key, cause in _KNOWN_CAUSES.items() if key in message), "unknown error")


def _server_url() -> str | None:
    if url := os.environ.get("TEST_DATABASE_URL"):
        return url
    try:
        from app.config import get_settings

        return str(get_settings().database_url)
    except ValidationError:
        return None


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    server_url = _server_url()
    if server_url is None:
        _unavailable("set TEST_DATABASE_URL (or DATABASE_URL in .env)")
        raise AssertionError("unreachable")

    # Connect to the built-in maintenance database: only the server and role must exist.
    server = make_url(server_url)
    admin_url = server.set(database="postgres")
    name = f"test_{uuid.uuid4().hex[:12]}"
    admin = create_engine(
        admin_url, isolation_level="AUTOCOMMIT", connect_args={"connect_timeout": 3}
    )
    try:
        with admin.connect() as conn:
            conn.execute(text(f'CREATE DATABASE "{name}"'))
    except OperationalError as exc:
        admin.dispose()
        _unavailable(f"cannot connect to {admin_url.host}:{admin_url.port}: {_cause(exc)}")

    try:
        yield admin_url.set(database=name).render_as_string(hide_password=False)
    finally:
        with admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()
