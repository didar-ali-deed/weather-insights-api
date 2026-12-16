"""Unit tests for deterministic weather insight calculations."""

import pytest

from app.services.insights import (
    classify_aqi,
    classify_comfort,
    compute_heat_index_c,
    compute_insights,
    compute_temperature_trend,
    summarize_rain_24h,
)


def test_heat_index_returns_temperature_for_mild_conditions() -> None:
    assert compute_heat_index_c(22.0, 35.0) == 22.0


def test_heat_index_increases_in_hot_humid_conditions() -> None:
    result = compute_heat_index_c(34.0, 70.0)
    assert result > 34.0


def test_comfort_boundaries() -> None:
    assert classify_comfort(14.9) == "Cold"
    assert classify_comfort(20.0) == "Comfortable"
    assert classify_comfort(27.1) == "Hot"


@pytest.mark.parametrize(
    ("us_aqi", "expected"),
    [
        (0, "Good"),
        (50, "Good"),
        (51, "Moderate"),
        (100, "Moderate"),
        (101, "Unhealthy for Sensitive Groups"),
        (150, "Unhealthy for Sensitive Groups"),
        (151, "Unhealthy"),
        (200, "Unhealthy"),
        (201, "Very Unhealthy"),
        (300, "Very Unhealthy"),
        (301, "Hazardous"),
    ],
)
def test_aqi_uses_us_aqi_category_boundaries(us_aqi: int, expected: str) -> None:
    assert classify_aqi(2.0, 10.0, float(us_aqi)) == expected


def test_aqi_fallback_uses_worst_available_particle_category() -> None:
    assert classify_aqi(5.0, 160.0) == "Unhealthy for Sensitive Groups"
    assert classify_aqi(60.0, 20.0) == "Unhealthy"


def test_aqi_is_unavailable_when_all_readings_are_missing() -> None:
    assert classify_aqi(None, None) == "Unavailable"


def test_compute_insights_preserves_missing_air_quality_readings() -> None:
    result = compute_insights(
        geo={
            "name": "Islamabad",
            "country": "Pakistan",
            "latitude": 33.69,
            "longitude": 73.06,
        },
        forecast={
            "current": {"temperature_2m": 28.0, "relative_humidity_2m": 60.0},
            "hourly": {"precipitation_probability": [None] * 24},
            "daily": {"temperature_2m_max": [], "temperature_2m_min": []},
        },
        air_quality_data={"current": {"pm2_5": None, "pm10": None, "us_aqi": None}},
    )

    assert result.air_quality.pm2_5 is None
    assert result.air_quality.pm10 is None
    assert result.air_quality.us_aqi is None
    assert result.air_quality.category == "Unavailable"
    assert "air quality data is unavailable" in result.recommendation


def test_upstream_us_aqi_takes_precedence_over_particle_fallback() -> None:
    result = compute_insights(
        geo={
            "name": "Islamabad",
            "country": "Pakistan",
            "latitude": 33.69,
            "longitude": 73.06,
        },
        forecast={
            "current": {"temperature_2m": 22.0, "relative_humidity_2m": 35.0},
            "hourly": {"precipitation_probability": []},
            "daily": {"temperature_2m_max": [], "temperature_2m_min": []},
        },
        air_quality_data={"current": {"pm2_5": 3.0, "pm10": 10.0, "us_aqi": 135}},
    )

    assert result.air_quality.category == "Unhealthy for Sensitive Groups"
    assert result.air_quality.us_aqi == 135.0


def test_rain_summary_handles_missing_data() -> None:
    result = summarize_rain_24h([])
    assert result.max_probability_percent == 0.0
    assert result.likely_rain is False
    assert "No precipitation data" in result.summary


def test_rain_summary_uses_next_24_hours_only() -> None:
    result = summarize_rain_24h([10.0] * 24 + [99.0])
    assert result.max_probability_percent == 10.0
    assert result.likely_rain is False


def test_temperature_trend_detects_rising_and_falling() -> None:
    rising = compute_temperature_trend([20, 22, 24], [10, 12, 14])
    falling = compute_temperature_trend([24, 22, 20], [14, 12, 10])
    assert rising.direction == "rising"
    assert falling.direction == "falling"


def test_temperature_trend_handles_insufficient_data() -> None:
    result = compute_temperature_trend([None], [None])
    assert result.direction == "stable"
    assert result.days_analyzed == 0
