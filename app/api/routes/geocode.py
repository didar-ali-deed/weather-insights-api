"""Geocode route."""

from fastapi import APIRouter, Depends

from app.api import get_cache, get_open_meteo_client, validate_city_query
from app.core.errors import UpstreamServiceError
from app.core.logging import get_logger
from app.schemas.geocode import GeocodeResponse
from app.services.open_meteo_client import OpenMeteoClient
from app.utils.cache import CityTTLCache

router = APIRouter(tags=["geocode"])
logger = get_logger(__name__)


@router.get("/geocode", response_model=GeocodeResponse)
async def geocode_city(
    city: str = Depends(validate_city_query),
    client: OpenMeteoClient = Depends(get_open_meteo_client),
    cache: CityTTLCache = Depends(get_cache),
) -> GeocodeResponse:
    """Resolve a city name to latitude, longitude, and country."""
    cache_key = CityTTLCache.build_key("geocode", city)
    cached = await cache.get(cache_key)
    if cached is not None:
        logger.info("Cache hit", extra={"endpoint": "geocode", "city": city})
        return cached

    result = await client.geocode(city)
    try:
        response = GeocodeResponse(
            city=result["name"],
            lat=result["latitude"],
            lon=result["longitude"],
            country=result.get("country", "Unknown"),
            timezone=result.get("timezone"),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise UpstreamServiceError("Invalid geocoding payload from upstream.") from exc

    await cache.set(cache_key, response)
    return response
