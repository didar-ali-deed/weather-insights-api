"""FastAPI application entrypoint."""

from fastapi import FastAPI

from app.api.routes.health import router as health_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger

logger = get_logger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.log_level)

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Weather and air quality insights API powered by Open-Meteo.",
    )
    application.include_router(health_router)
    logger.info("Application initialized", extra={"version": settings.app_version})
    return application


app = create_app()
