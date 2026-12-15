"""Unit tests for deterministic weather insight calculations."""

from app.services.insights import (
    classify_aqi,
    classify_comfort,
    compute_heat_index_c,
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


def test_aqi_uses_worst_particle_category() -> None:
    assert classify_aqi(5.0, 20.0) == "Good"
    assert classify_aqi(13.0, 20.0) == "Moderate"
    assert classify_aqi(5.0, 160.0) == "Unhealthy"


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
