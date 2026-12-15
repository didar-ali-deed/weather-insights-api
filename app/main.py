"""FastAPI application entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.api.routes.geocode import router as geocode_router
from app.api.routes.health import router as health_router
from app.api.routes.insights import router as insights_router
from app.api.routes.weather import router as weather_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.utils.cache import CityTTLCache

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Manage shared resources across application startup and shutdown."""
    settings = get_settings()
    async with httpx.AsyncClient(timeout=settings.http_timeout_seconds) as client:
        application.state.http_client = client
        logger.info("HTTP client initialized")
        yield
    logger.info("HTTP client closed")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.log_level)

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Weather and air quality insights API powered by Open-Meteo.",
        lifespan=lifespan,
    )
    application.state.cache = CityTTLCache(
        maxsize=settings.cache_maxsize,
        ttl=settings.cache_ttl_seconds,
    )
    application.include_router(health_router)
    application.include_router(geocode_router)
    application.include_router(weather_router)
    application.include_router(insights_router)
    logger.info("Application initialized", extra={"version": settings.app_version})
    return application


app = create_app()
