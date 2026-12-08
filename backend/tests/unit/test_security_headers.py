import pytest
from fastapi.testclient import TestClient

from app.security import SECURITY_HEADERS


@pytest.mark.parametrize("path", ["/", "/health", "/static/js/app.js", "/does-not-exist"])
def test_security_headers_on_every_response(client: TestClient, path: str) -> None:
    response = client.get(path)

    for name, value in SECURITY_HEADERS.items():
        assert response.headers[name] == value


def test_csp_forbids_inline_scripts_and_framing() -> None:
    csp = SECURITY_HEADERS["Content-Security-Policy"]

    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "unsafe-inline" not in csp
    assert "unsafe-eval" not in csp
    assert "frame-ancestors 'none'" in csp


def test_api_docs_page_is_exempt_from_csp(client: TestClient) -> None:
    response = client.get("/docs")

    assert response.status_code == 200
    assert "content-security-policy" not in response.headers
    assert response.headers["x-content-type-options"] == "nosniff"
