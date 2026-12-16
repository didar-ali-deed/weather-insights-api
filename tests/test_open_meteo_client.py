"""Isolated tests for the asynchronous Open-Meteo HTTP client."""

import httpx
import pytest
import respx

from app.core.config import Settings
from app.core.errors import CityNotFoundError, UpstreamServiceError
from app.services.open_meteo_client import OpenMeteoClient


@pytest.mark.asyncio
@respx.mock
async def test_geocode_returns_first_matching_city() -> None:
    settings = Settings(
        open_meteo_geocoding_url="https://geo.test/search",
        http_max_retries=1,
    )
    respx.get("https://geo.test/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {
                        "name": "Islamabad",
                        "latitude": 33.69,
                        "longitude": 73.06,
                        "country": "Pakistan",
                    }
                ]
            },
        )
    )

    async with httpx.AsyncClient() as http:
        result = await OpenMeteoClient(http, settings).geocode("Islamabad")

    assert result["name"] == "Islamabad"
    assert result["latitude"] == 33.69


@pytest.mark.asyncio
@respx.mock
async def test_geocode_raises_city_not_found_for_empty_results() -> None:
    settings = Settings(
        open_meteo_geocoding_url="https://geo.test/search",
        http_max_retries=1,
    )
    respx.get("https://geo.test/search").mock(
        return_value=httpx.Response(200, json={"results": []})
    )

    async with httpx.AsyncClient() as http:
        with pytest.raises(CityNotFoundError):
            await OpenMeteoClient(http, settings).geocode("Unknown place")


@pytest.mark.asyncio
@respx.mock
async def test_geocode_rejects_non_list_results_payload() -> None:
    settings = Settings(
        open_meteo_geocoding_url="https://geo.test/search",
        http_max_retries=1,
    )
    respx.get("https://geo.test/search").mock(
        return_value=httpx.Response(200, json={"results": {"name": "Islamabad"}})
    )

    async with httpx.AsyncClient() as http:
        with pytest.raises(UpstreamServiceError, match="invalid response"):
            await OpenMeteoClient(http, settings).geocode("Islamabad")


@pytest.mark.asyncio
@respx.mock
async def test_non_object_json_payload_is_mapped_to_safe_upstream_error() -> None:
    settings = Settings(
        open_meteo_geocoding_url="https://geo.test/search",
        http_max_retries=1,
    )
    respx.get("https://geo.test/search").mock(
        return_value=httpx.Response(200, json=[])
    )

    async with httpx.AsyncClient() as http:
        with pytest.raises(UpstreamServiceError) as error:
            await OpenMeteoClient(http, settings).geocode("Islamabad")

    assert str(error.value) == "Weather provider request failed. Please try again later."
    assert "geo.test" not in str(error.value)


@pytest.mark.asyncio
@respx.mock
async def test_upstream_server_error_is_mapped_without_leaking_provider_details() -> None:
    settings = Settings(
        open_meteo_geocoding_url="https://geo.test/search",
        http_max_retries=1,
    )
    respx.get("https://geo.test/search").mock(
        return_value=httpx.Response(503, json={"reason": "maintenance"})
    )

    async with httpx.AsyncClient() as http:
        with pytest.raises(UpstreamServiceError) as error:
            await OpenMeteoClient(http, settings).geocode("Islamabad")

    assert "geo.test" not in str(error.value)
    assert "maintenance" not in str(error.value)
