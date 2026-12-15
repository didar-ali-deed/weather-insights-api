"""FastAPI application entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse
from slowapi import Limiter
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.api.routes.geocode import router as geocode_router
from app.api.routes.health import router as health_router
from app.api.routes.insights import router as insights_router
from app.api.routes.weather import router as weather_router
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.utils.cache import CityTTLCache

logger = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the application with one consistent settings instance."""
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        """Manage shared resources using this app instance's resolved settings."""
        async with httpx.AsyncClient(
            timeout=resolved_settings.http_timeout_seconds
        ) as client:
            application.state.http_client = client
            logger.info("HTTP client initialized")
            try:
                yield
            finally:
                application.state.http_client = None
                logger.info("HTTP client closed")

    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description="Weather and air quality insights API powered by Open-Meteo.",
        lifespan=lifespan,
    )
    # Ensure every dependency uses the same settings object as the app factory.
    application.dependency_overrides[get_settings] = lambda: resolved_settings

    application.state.cache = CityTTLCache(
        maxsize=resolved_settings.cache_maxsize,
        ttl=resolved_settings.cache_ttl_seconds,
    )
    application.state.limiter = Limiter(
        key_func=get_remote_address,
        default_limits=[resolved_settings.rate_limit],
        headers_enabled=True,
    )
    application.add_middleware(SlowAPIMiddleware)
    register_exception_handlers(application)

    application.include_router(health_router)
    application.include_router(geocode_router)
    application.include_router(weather_router)
    application.include_router(insights_router)

    dashboard_file = Path(__file__).parent / "web" / "dashboard.html"

    @application.get("/dashboard", include_in_schema=False)
    async def dashboard() -> FileResponse:
        """Serve the browser-based weather dashboard."""
        return FileResponse(dashboard_file, media_type="text/html")

    logger.info("Application initialized", extra={"version": resolved_settings.app_version})
    return application


app = create_app()
