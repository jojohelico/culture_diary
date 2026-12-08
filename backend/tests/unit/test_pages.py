from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.testclient import TestClient

from app.flash import flash
from app.main import create_app
from app.templating import render
from tests.conftest import make_settings

HTMX = {"HX-Request": "true"}


def make_app_with_test_routes() -> FastAPI:
    app = create_app(make_settings())

    @app.get("/_test/render")
    def render_route(request: Request) -> HTMLResponse:
        return render(request, "pages/home.html", fragment="partials/flash.html")

    @app.get("/_test/flash")
    def flash_route(request: Request) -> RedirectResponse:
        flash(request, "Saved!", "success")
        return RedirectResponse("/", status_code=303)

    return app


def test_home_page_renders_layout_in_french(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    assert '<html lang="fr">' in html
    assert 'data-testid="nav-top"' in html
    assert 'data-testid="nav-bottom"' in html
    assert 'data-testid="empty-state"' in html
    assert "Calendrier" in html
    assert "Calendar" not in html


def test_layout_loads_local_assets_only(client: TestClient) -> None:
    html = client.get("/").text

    assert 'href="/static/css/app.css"' in html
    assert 'src="/static/vendor/htmx-2.0.11.min.js"' in html
    assert 'src="/static/js/app.js"' in html
    assert "http://" not in html and "https://" not in html


def test_render_returns_full_page_without_htmx() -> None:
    client = TestClient(make_app_with_test_routes())

    response = client.get("/_test/render")

    assert "<html" in response.text
    assert "HX-Request" in response.headers["vary"]


def test_render_returns_fragment_for_htmx_requests() -> None:
    client = TestClient(make_app_with_test_routes())

    response = client.get("/_test/render", headers=HTMX)

    assert "<html" not in response.text
    assert 'data-testid="flash-messages"' in response.text
    assert "HX-Request" in response.headers["vary"]


def test_render_returns_full_page_for_history_restore() -> None:
    client = TestClient(make_app_with_test_routes())

    response = client.get("/_test/render", headers={**HTMX, "HX-History-Restore-Request": "true"})

    assert "<html" in response.text


def test_page_without_fragment_does_not_vary_on_htmx(client: TestClient) -> None:
    assert "HX-Request" not in client.get("/").headers.get("vary", "")


def test_flash_message_is_shown_once() -> None:
    client = TestClient(make_app_with_test_routes())

    first = client.get("/_test/flash")  # redirect followed to /
    second = client.get("/")

    assert 'data-testid="flash-success"' in first.text
    assert "Saved!" in first.text
    assert "Saved!" not in second.text


def test_flash_messages_are_escaped() -> None:
    app = create_app(make_settings())

    @app.get("/_test/xss")
    def xss(request: Request) -> RedirectResponse:
        flash(request, "<script>alert(1)</script>", "error")
        return RedirectResponse("/", status_code=303)

    html = TestClient(app).get("/_test/xss").text

    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_nav_marks_current_page() -> None:
    app = create_app(make_settings())

    @app.get("/calendar")
    def calendar(request: Request) -> HTMLResponse:
        return render(request, "pages/home.html")

    html = TestClient(app).get("/calendar").text

    assert html.count('aria-current="page"') == 2  # top bar and bottom bar


def test_static_files_are_served(client: TestClient) -> None:
    js = client.get("/static/js/app.js")
    htmx = client.get("/static/vendor/htmx-2.0.11.min.js")

    assert js.status_code == 200
    assert "htmx:beforeSwap" in js.text
    assert htmx.status_code == 200


def test_session_cookie_is_secure_outside_local() -> None:
    app = create_app(make_settings(app_env="prod", auth_mode="cognito", session_secret="s" * 40))

    @app.get("/_test/flash")
    def flash_route(request: Request) -> RedirectResponse:
        flash(request, "hi")
        return RedirectResponse("/health", status_code=303)

    response = TestClient(app, base_url="https://testserver").get(
        "/_test/flash", follow_redirects=False
    )
    cookie = response.headers["set-cookie"].lower()

    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=lax" in cookie
