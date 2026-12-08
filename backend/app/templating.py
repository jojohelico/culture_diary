"""Jinja2 environment and the render() helper shared by all HTML routes."""

from pathlib import Path
from typing import Any

from babel.support import NullTranslations
from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from app.flash import get_flashed_messages
from app.i18n import DEFAULT_LOCALE

APP_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = APP_DIR / "templates"
STATIC_DIR = APP_DIR / "static"


def static_url(path: str) -> str:
    """URL of a file under app/static. Single place to add cache-busting hashes later (T3.6)."""
    return f"/static/{path.lstrip('/')}"


def create_templates(translations: NullTranslations) -> Jinja2Templates:
    env = Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        autoescape=True,
        undefined=StrictUndefined,
        extensions=["jinja2.ext.i18n"],
        trim_blocks=True,
        lstrip_blocks=True,
    )
    # Added by the i18n extension; provides _(), gettext() and ngettext() in templates.
    env.install_gettext_translations(translations, newstyle=True)  # type: ignore[attr-defined]
    env.globals.update(
        static_url=static_url,
        get_flashed_messages=get_flashed_messages,
        lang=DEFAULT_LOCALE,
    )
    return Jinja2Templates(env=env)


def is_htmx(request: Request) -> bool:
    return request.headers.get("HX-Request") == "true"


def render(
    request: Request,
    template: str,
    context: dict[str, Any] | None = None,
    *,
    fragment: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    """Render a full page, or only `fragment` when the request comes from htmx.

    A history-restore request (back button after a cache miss) always gets the full page.
    """
    templates: Jinja2Templates = request.app.state.templates
    wants_fragment = (
        fragment is not None
        and is_htmx(request)
        and request.headers.get("HX-History-Restore-Request") != "true"
    )
    name = fragment if wants_fragment and fragment else template
    response = templates.TemplateResponse(request, name, context or {}, status_code=status_code)
    if fragment is not None:
        # The body depends on the HX-Request header: caches must keep both variants apart.
        response.headers.append("Vary", "HX-Request")
    return response
