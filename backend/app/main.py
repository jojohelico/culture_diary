from fastapi import FastAPI

from app.config import Settings, get_settings
from app.routers import health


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

    app.include_router(health.router)
    return app
