"""Weather and air quality insights route."""

import asyncio

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api import get_cache, get_open_meteo_client
from app.core.logging import get_logger
from app.schemas.insights import InsightsResponse
from app.services.insights import compute_insights
from app.services.open_meteo_client import OpenMeteoClient, _RetryableStatusError
from app.utils.cache import CityTTLCache

router = APIRouter(tags=["insights"])
logger = get_logger(__name__)


@router.get("/insights", response_model=InsightsResponse)
async def get_insights(
    city: str = Query(..., min_length=1, max_length=100, description="City name"),
    client: OpenMeteoClient = Depends(get_open_meteo_client),
    cache: CityTTLCache = Depends(get_cache),
) -> InsightsResponse:
    """Compute comfort, air quality, 24h rain, and 7-day trend insights for a city."""
    normalized_city = city.strip()
    if not normalized_city:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="City query parameter must not be blank.",
        )

    cache_key = CityTTLCache.build_key("insights", normalized_city)
    cached = await cache.get(cache_key)
    if cached is not None:
        logger.info("Cache hit", extra={"endpoint": "insights", "city": normalized_city})
        return cached

    try:
        geo = await client.geocode(normalized_city)
        lat = geo["latitude"]
        lon = geo["longitude"]
        forecast, air_quality = await asyncio.gather(
            client.get_forecast(latitude=lat, longitude=lon, days=7),
            client.get_air_quality(latitude=lat, longitude=lon),
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (httpx.HTTPError, _RetryableStatusError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Upstream weather or air quality service failed.",
        ) from exc

    response = compute_insights(geo=geo, forecast=forecast, air_quality_data=air_quality)
    await cache.set(cache_key, response)
    return response
