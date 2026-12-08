from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.config import Settings, get_settings
from app.i18n import activate, load_translations
from app.routers import health, pages
from app.security import SecurityHeadersMiddleware
from app.templating import STATIC_DIR, create_templates

SESSION_MAX_AGE = 14 * 24 * 3600  # spec section 8


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory. Run with `uvicorn app.main:create_app --factory`."""
    settings = settings or get_settings()

    # Interactive API docs only on a developer machine.
    docs_enabled = settings.is_local
    app = FastAPI(
        title="Culture Diary",
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    app.state.settings = settings

    # Locally, compile the .po in memory so catalogue edits apply on reload.
    translations = load_translations(from_source=settings.is_local)
    activate(translations)
    app.state.templates = create_templates(translations)

    # Last added = outermost: security headers wrap everything, including errors.
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret.get_secret_value(),
        session_cookie="session",
        max_age=SESSION_MAX_AGE,
        same_site="lax",
        https_only=not settings.is_local,
    )
    app.add_middleware(SecurityHeadersMiddleware)

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.include_router(health.router)
    app.include_router(pages.router)
    return app
