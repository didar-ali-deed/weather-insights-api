"""Async Open-Meteo API client with timeouts and exponential-backoff retries."""

from typing import Any

import httpx
from tenacity import AsyncRetrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import Settings
from app.core.errors import CityNotFoundError, UpstreamServiceError
from app.core.logging import get_logger

logger = get_logger(__name__)

_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


class _RetryableStatusError(Exception):
    """Internal exception signaling a transient upstream HTTP status."""

    def __init__(self, status_code: int, url: str) -> None:
        self.status_code = status_code
        self.url = url
        super().__init__(f"Upstream returned status {status_code} for {url}")


class OpenMeteoClient:
    """Async client for Open-Meteo geocoding, forecast, and air-quality endpoints."""

    def __init__(self, client: httpx.AsyncClient, settings: Settings) -> None:
        self._client = client
        self._settings = settings

    async def _get_json(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        """Execute a GET request with timeout and tenacity retries, returning parsed JSON."""
        retrying = AsyncRetrying(
            stop=stop_after_attempt(self._settings.http_max_retries),
            wait=wait_exponential(multiplier=0.1, min=0.1, max=1.0),
            retry=retry_if_exception_type((httpx.TransportError, _RetryableStatusError)),
            reraise=True,
        )

        try:
            async for attempt in retrying:
                with attempt:
                    response = await self._client.get(
                        url,
                        params=params,
                        timeout=self._settings.http_timeout_seconds,
                    )
                    if response.status_code in _RETRYABLE_STATUS_CODES:
                        logger.warning(
                            "Retryable upstream status",
                            extra={
                                "url": url,
                                "status_code": response.status_code,
                                "attempt": attempt.retry_state.attempt_number,
                            },
                        )
                        raise _RetryableStatusError(response.status_code, url)
                    response.raise_for_status()
                    payload = response.json()
                    if not isinstance(payload, dict):
                        raise ValueError("Upstream response must be a JSON object.")
                    return payload
        except (httpx.HTTPError, _RetryableStatusError, ValueError) as exc:
            logger.error(
                "Upstream Open-Meteo request failed",
                extra={"url": url, "error": str(exc)},
            )
            raise UpstreamServiceError(
                "Weather provider request failed. Please try again later."
            ) from exc

        raise UpstreamServiceError("Upstream request terminated unexpectedly.")

    async def geocode(self, city: str) -> dict[str, Any]:
        """Look up geographic coordinates for a city name."""
        logger.info("Fetching geocode", extra={"city": city})
        data = await self._get_json(
            self._settings.open_meteo_geocoding_url,
            params={"name": city, "count": 1, "language": "en", "format": "json"},
        )
        results = data.get("results") or []
        if not isinstance(results, list):
            raise UpstreamServiceError("Geocoding provider returned an invalid response.")
        if not results:
            raise CityNotFoundError(city)
        if not isinstance(results[0], dict):
            raise UpstreamServiceError("Geocoding provider returned an invalid city record.")
        return results[0]

    async def get_forecast(
        self, latitude: float, longitude: float, days: int = 3
    ) -> dict[str, Any]:
        """Fetch hourly, daily, and current weather forecast for coordinates."""
        logger.info(
            "Fetching weather forecast",
            extra={"latitude": latitude, "longitude": longitude, "days": days},
        )
        return await self._get_json(
            self._settings.open_meteo_forecast_url,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,relative_humidity_2m,apparent_temperature,"
                    "precipitation,wind_speed_10m,weather_code"
                ),
                "hourly": (
                    "temperature_2m,relative_humidity_2m,precipitation_probability,precipitation"
                ),
                "daily": (
                    "temperature_2m_max,temperature_2m_min,"
                    "precipitation_probability_max,precipitation_sum,weather_code"
                ),
                "forecast_days": days,
                "timezone": "auto",
            },
        )

    async def get_air_quality(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Fetch current air quality metrics (PM2.5, PM10) for coordinates."""
        logger.info(
            "Fetching air quality",
            extra={"latitude": latitude, "longitude": longitude},
        )
        return await self._get_json(
            self._settings.open_meteo_air_quality_url,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": "pm10,pm2_5,us_aqi,european_aqi",
                "timezone": "auto",
            },
        )
