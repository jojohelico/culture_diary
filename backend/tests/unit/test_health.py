from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import make_settings


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_does_not_need_a_database() -> None:
    # Nothing listens on port 1: any DB access would fail.
    settings = make_settings(database_url="postgresql+psycopg://x:x@127.0.0.1:1/none")
    with TestClient(create_app(settings)) as client:
        assert client.get("/health").status_code == 200


def test_api_docs_only_exposed_locally() -> None:
    local = TestClient(create_app(make_settings()))
    assert local.get("/docs").status_code == 200

    remote = TestClient(
        create_app(make_settings(app_env="dev", auth_mode="cognito", session_secret="x" * 40))
    )
    assert remote.get("/docs").status_code == 404
    assert remote.get("/openapi.json").status_code == 404
