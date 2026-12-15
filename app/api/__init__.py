"""API package and shared FastAPI dependencies."""

from collections.abc import AsyncIterator

import httpx
from fastapi import Depends, Query, Request

from app.core.config import Settings, get_settings
from app.core.errors import InvalidInputError
from app.services.open_meteo_client import OpenMeteoClient
from app.utils.cache import CityTTLCache


def validate_city_query(
    city: str = Query(..., min_length=1, max_length=100, description="City name"),
) -> str:
    """Validate and normalize the city query parameter."""
    normalized = city.strip()
    if not normalized:
        raise InvalidInputError("City query parameter must not be blank.")
    return normalized


def get_cache(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> CityTTLCache:
    """Return the application's shared CityTTLCache instance."""
    cache: CityTTLCache | None = getattr(request.app.state, "cache", None)
    if cache is None:
        cache = CityTTLCache(
            maxsize=settings.cache_maxsize,
            ttl=settings.cache_ttl_seconds,
        )
        request.app.state.cache = cache
    return cache


async def get_open_meteo_client(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> AsyncIterator[OpenMeteoClient]:
    """Yield an OpenMeteoClient backed by the app's shared HTTP client."""
    http_client: httpx.AsyncClient | None = getattr(request.app.state, "http_client", None)
    if http_client is not None:
        yield OpenMeteoClient(client=http_client, settings=settings)
        return

    async with httpx.AsyncClient(timeout=settings.http_timeout_seconds) as client:
        yield OpenMeteoClient(client=client, settings=settings)
