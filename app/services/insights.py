"""Pure computation service for weather and air quality insights."""

from typing import Any

import numpy as np

from app.schemas.insights import (
    AirQualityInsight,
    AqiCategory,
    ComfortInsight,
    ComfortLevel,
    InsightsResponse,
    RainInsight,
    TemperatureTrend,
    TrendInsight,
)

_RAIN_LIKELY_THRESHOLD = 50.0
_TREND_SLOPE_THRESHOLD = 0.3


def compute_heat_index_c(temperature_c: float, humidity_percent: float) -> float:
    """Compute heat index in Celsius using the NOAA Rothfusz regression when applicable."""
    if temperature_c < 27.0 or humidity_percent < 40.0:
        return round(temperature_c, 1)

    temp_f = temperature_c * 9.0 / 5.0 + 32.0
    rh = humidity_percent
    hi_f = (
        -42.379
        + 2.04901523 * temp_f
        + 10.14333127 * rh
        - 0.22475541 * temp_f * rh
        - 0.00683783 * temp_f * temp_f
        - 0.05481717 * rh * rh
        + 0.00122874 * temp_f * temp_f * rh
        + 0.00085282 * temp_f * rh * rh
        - 0.00000199 * temp_f * temp_f * rh * rh
    )
    hi_c = (hi_f - 32.0) * 5.0 / 9.0
    return round(hi_c, 1)


def classify_comfort(heat_index_c: float) -> ComfortLevel:
    """Classify thermal comfort level from effective temperature in Celsius."""
    if heat_index_c < 15.0:
        return "Cold"
    if heat_index_c > 27.0:
        return "Hot"
    return "Comfortable"


def classify_aqi(pm2_5: float, pm10: float) -> AqiCategory:
    """Classify air quality into Good, Moderate, or Unhealthy from PM2.5 and PM10."""
    if pm2_5 > 35.4 or pm10 > 154.0:
        return "Unhealthy"
    if pm2_5 > 12.0 or pm10 > 54.0:
        return "Moderate"
    return "Good"


def summarize_rain_24h(hourly_probabilities: list[float | int | None]) -> RainInsight:
    """Summarize precipitation probabilities over the next 24 hours."""
    next_24h = [float(p) for p in hourly_probabilities[:24] if p is not None]
    if not next_24h:
        return RainInsight(
            max_probability_percent=0.0,
            avg_probability_percent=0.0,
            likely_rain=False,
            summary="No precipitation data available for the next 24h.",
        )

    max_prob = round(max(next_24h), 1)
    avg_prob = round(sum(next_24h) / len(next_24h), 1)
    likely_rain = max_prob >= _RAIN_LIKELY_THRESHOLD

    if max_prob >= 60.0:
        summary = f"High chance of rain in the next 24h (peak {max_prob:.0f}%)."
    elif max_prob >= 30.0:
        summary = f"Moderate chance of rain in the next 24h (peak {max_prob:.0f}%)."
    else:
        summary = f"Low chance of rain in the next 24h (peak {max_prob:.0f}%)."

    return RainInsight(
        max_probability_percent=max_prob,
        avg_probability_percent=avg_prob,
        likely_rain=likely_rain,
        summary=summary,
    )


def compute_temperature_trend(
    daily_max_c: list[float | None],
    daily_min_c: list[float | None],
) -> TrendInsight:
    """Compute 7-day temperature trend via simple linear regression using numpy."""
    midpoints = [
        (float(hi) + float(lo)) / 2.0
        for hi, lo in zip(daily_max_c[:7], daily_min_c[:7], strict=False)
        if hi is not None and lo is not None
    ]
    if len(midpoints) < 2:
        return TrendInsight(direction="stable", slope_c_per_day=0.0, days_analyzed=len(midpoints))

    x = np.arange(len(midpoints), dtype=float)
    y = np.array(midpoints, dtype=float)
    slope = float(np.polyfit(x, y, 1)[0])
    rounded_slope = round(slope, 2)

    direction: TemperatureTrend
    if slope >= _TREND_SLOPE_THRESHOLD:
        direction = "rising"
    elif slope <= -_TREND_SLOPE_THRESHOLD:
        direction = "falling"
    else:
        direction = "stable"

    return TrendInsight(
        direction=direction,
        slope_c_per_day=rounded_slope,
        days_analyzed=len(midpoints),
    )


def build_recommendation(
    comfort: ComfortInsight,
    air_quality: AirQualityInsight,
    rain: RainInsight,
    trend: TrendInsight,
) -> str:
    """Generate a concise plain-text recommendation from computed insights."""
    clauses: list[str] = []

    if rain.likely_rain:
        clauses.append("Carry an umbrella")
    elif rain.max_probability_percent >= 30.0:
        clauses.append("Pack a light rain layer just in case")

    if comfort.comfort_level == "Hot":
        clauses.append("stay hydrated and limit midday sun")
    elif comfort.comfort_level == "Cold":
        clauses.append("dress warmly")
    elif not clauses:
        clauses.append("Conditions are comfortable for outdoor plans")

    if air_quality.category == "Unhealthy":
        clauses.append("air quality is unhealthy—minimize prolonged outdoor exertion")
    elif air_quality.category == "Moderate":
        clauses.append("air quality is moderate")
    else:
        clauses.append("air quality is good")

    if trend.direction == "rising":
        clauses.append("temperatures are trending warmer this week")
    elif trend.direction == "falling":
        clauses.append("temperatures are trending cooler this week")

    sentence = ", ".join(clauses)
    return f"{sentence[0].upper()}{sentence[1:]}."


def compute_insights(
    geo: dict[str, Any],
    forecast: dict[str, Any],
    air_quality_data: dict[str, Any],
) -> InsightsResponse:
    """Aggregate raw Open-Meteo responses into computed weather and AQI insights."""
    current_weather = forecast.get("current", {})
    hourly_weather = forecast.get("hourly", {})
    daily_weather = forecast.get("daily", {})
    current_aq = air_quality_data.get("current", {})

    temp_c = float(current_weather["temperature_2m"])
    humidity = float(current_weather["relative_humidity_2m"])
    heat_index_c = compute_heat_index_c(temp_c, humidity)
    comfort = ComfortInsight(
        temperature_c=temp_c,
        humidity_percent=humidity,
        heat_index_c=heat_index_c,
        comfort_level=classify_comfort(heat_index_c),
    )

    pm2_5 = float(current_aq.get("pm2_5") or 0.0)
    pm10 = float(current_aq.get("pm10") or 0.0)
    air_quality = AirQualityInsight(
        pm2_5=pm2_5,
        pm10=pm10,
        category=classify_aqi(pm2_5, pm10),
    )

    rain = summarize_rain_24h(hourly_weather.get("precipitation_probability", []))
    trend = compute_temperature_trend(
        daily_weather.get("temperature_2m_max", []),
        daily_weather.get("temperature_2m_min", []),
    )
    recommendation = build_recommendation(
        comfort=comfort,
        air_quality=air_quality,
        rain=rain,
        trend=trend,
    )

    return InsightsResponse(
        city=geo["name"],
        country=geo.get("country", "Unknown"),
        lat=geo["latitude"],
        lon=geo["longitude"],
        comfort=comfort,
        air_quality=air_quality,
        rain_24h=rain,
        temperature_trend_7d=trend,
        recommendation=recommendation,
    )
