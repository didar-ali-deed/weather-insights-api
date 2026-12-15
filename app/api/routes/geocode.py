"""Geocode route."""

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api import get_cache, get_open_meteo_client
from app.core.logging import get_logger
from app.schemas.geocode import GeocodeResponse
from app.services.open_meteo_client import OpenMeteoClient, _RetryableStatusError
from app.utils.cache import CityTTLCache

router = APIRouter(tags=["geocode"])
logger = get_logger(__name__)


@router.get("/geocode", response_model=GeocodeResponse)
async def geocode_city(
    city: str = Query(..., min_length=1, max_length=100, description="City name to look up"),
    client: OpenMeteoClient = Depends(get_open_meteo_client),
    cache: CityTTLCache = Depends(get_cache),
) -> GeocodeResponse:
    """Resolve a city name to latitude, longitude, and country."""
    normalized_city = city.strip()
    if not normalized_city:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="City query parameter must not be blank.",
        )

    cache_key = CityTTLCache.build_key("geocode", normalized_city)
    cached = await cache.get(cache_key)
    if cached is not None:
        logger.info("Cache hit", extra={"endpoint": "geocode", "city": normalized_city})
        return cached

    try:
        result = await client.geocode(normalized_city)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (httpx.HTTPError, _RetryableStatusError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Upstream geocoding service failed.",
        ) from exc

    response = GeocodeResponse(
        city=result["name"],
        lat=result["latitude"],
        lon=result["longitude"],
        country=result.get("country", "Unknown"),
        timezone=result.get("timezone"),
    )
    await cache.set(cache_key, response)
    return response
