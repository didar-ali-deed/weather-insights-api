"""Weather forecast route."""

from typing import Any

from fastapi import APIRouter, Depends, Query

from app.api import get_cache, get_open_meteo_client, validate_city_query
from app.core.errors import UpstreamServiceError
from app.core.logging import get_logger
from app.schemas.weather import CurrentWeather, DailyForecast, WeatherResponse
from app.services.open_meteo_client import OpenMeteoClient
from app.utils.cache import CityTTLCache

router = APIRouter(tags=["weather"])
logger = get_logger(__name__)


def _normalize_forecast(
    geo: dict[str, Any],
    forecast: dict[str, Any],
    days: int,
) -> WeatherResponse:
    """Transform raw Open-Meteo geocode and forecast payloads into WeatherResponse."""
    current_raw = forecast.get("current", {})
    daily_raw = forecast.get("daily", {})

    dates = daily_raw.get("time", [])
    temp_max = daily_raw.get("temperature_2m_max", [])
    temp_min = daily_raw.get("temperature_2m_min", [])
    precip_prob = daily_raw.get("precipitation_probability_max", [])
    precip_sum = daily_raw.get("precipitation_sum", [])
    weather_codes = daily_raw.get("weather_code", [])

    daily_items = [
        DailyForecast(
            date=dates[i],
            temp_max_c=temp_max[i],
            temp_min_c=temp_min[i],
            precipitation_probability_max=precip_prob[i] if precip_prob[i] is not None else 0.0,
            precipitation_sum_mm=precip_sum[i] if precip_sum[i] is not None else 0.0,
            weather_code=weather_codes[i],
        )
        for i in range(min(days, len(dates)))
    ]

    return WeatherResponse(
        city=geo["name"],
        country=geo.get("country", "Unknown"),
        lat=geo["latitude"],
        lon=geo["longitude"],
        timezone=forecast.get("timezone", geo.get("timezone", "UTC")),
        days=len(daily_items),
        current=CurrentWeather(
            temperature_c=current_raw["temperature_2m"],
            apparent_temperature_c=current_raw["apparent_temperature"],
            humidity_percent=current_raw["relative_humidity_2m"],
            wind_speed_kmh=current_raw["wind_speed_10m"],
            precipitation_mm=current_raw["precipitation"],
            weather_code=current_raw["weather_code"],
        ),
        daily=daily_items,
    )


@router.get("/weather", response_model=WeatherResponse)
async def get_weather(
    city: str = Depends(validate_city_query),
    days: int = Query(3, ge=1, le=7, description="Number of forecast days (1-7)"),
    client: OpenMeteoClient = Depends(get_open_meteo_client),
    cache: CityTTLCache = Depends(get_cache),
) -> WeatherResponse:
    """Fetch and normalize current conditions and multi-day forecast for a city."""
    cache_key = CityTTLCache.build_key("weather", city, days)
    cached = await cache.get(cache_key)
    if cached is not None:
        logger.info("Cache hit", extra={"endpoint": "weather", "city": city, "days": days})
        return cached

    geo = await client.geocode(city)
    forecast = await client.get_forecast(
        latitude=geo["latitude"],
        longitude=geo["longitude"],
        days=days,
    )

    try:
        response = _normalize_forecast(geo=geo, forecast=forecast, days=days)
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise UpstreamServiceError("Invalid forecast payload from upstream.") from exc

    await cache.set(cache_key, response)
    return response
