"""Weather and air quality insights route."""

import asyncio

from fastapi import APIRouter, Depends

from app.api import get_cache, get_open_meteo_client, validate_city_query
from app.core.errors import UpstreamServiceError
from app.core.logging import get_logger
from app.schemas.insights import InsightsResponse
from app.services.insights import compute_insights
from app.services.open_meteo_client import OpenMeteoClient
from app.utils.cache import CityTTLCache

router = APIRouter(tags=["insights"])
logger = get_logger(__name__)


@router.get("/insights", response_model=InsightsResponse)
async def get_insights(
    city: str = Depends(validate_city_query),
    client: OpenMeteoClient = Depends(get_open_meteo_client),
    cache: CityTTLCache = Depends(get_cache),
) -> InsightsResponse:
    """Compute comfort, air quality, 24h rain, and 7-day trend insights for a city."""
    cache_key = CityTTLCache.build_key("insights", city)
    cached = await cache.get(cache_key)
    if cached is not None:
        logger.info("Cache hit", extra={"endpoint": "insights", "city": city})
        return cached

    geo = await client.geocode(city)
    lat = geo["latitude"]
    lon = geo["longitude"]
    forecast, air_quality = await asyncio.gather(
        client.get_forecast(latitude=lat, longitude=lon, days=7),
        client.get_air_quality(latitude=lat, longitude=lon),
    )

    try:
        response = compute_insights(geo=geo, forecast=forecast, air_quality_data=air_quality)
    except (KeyError, TypeError, ValueError) as exc:
        raise UpstreamServiceError("Invalid weather or air quality payload from upstream.") from exc

    await cache.set(cache_key, response)
    return response
