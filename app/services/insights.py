"""Pure computation service for weather and air quality insights."""

import math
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

_AQI_CATEGORIES: tuple[tuple[float, AqiCategory], ...] = (
    (50.0, "Good"),
    (100.0, "Moderate"),
    (150.0, "Unhealthy for Sensitive Groups"),
    (200.0, "Unhealthy"),
    (300.0, "Very Unhealthy"),
)
_CATEGORY_RANK: dict[AqiCategory, int] = {
    "Good": 0,
    "Moderate": 1,
    "Unhealthy for Sensitive Groups": 2,
    "Unhealthy": 3,
    "Very Unhealthy": 4,
    "Hazardous": 5,
    "Unavailable": -1,
}
_PM25_BREAKPOINTS: tuple[tuple[float, AqiCategory], ...] = (
    (9.0, "Good"),
    (35.4, "Moderate"),
    (55.4, "Unhealthy for Sensitive Groups"),
    (125.4, "Unhealthy"),
    (225.4, "Very Unhealthy"),
    (500.4, "Hazardous"),
)
_PM10_BREAKPOINTS: tuple[tuple[float, AqiCategory], ...] = (
    (54.0, "Good"),
    (154.0, "Moderate"),
    (254.0, "Unhealthy for Sensitive Groups"),
    (354.0, "Unhealthy"),
    (424.0, "Very Unhealthy"),
    (604.0, "Hazardous"),
)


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


def _category_from_breakpoints(
    value: float,
    breakpoints: tuple[tuple[float, AqiCategory], ...],
) -> AqiCategory:
    """Return the category for a concentration using its pollutant breakpoints."""
    for upper_bound, category in breakpoints:
        if value <= upper_bound:
            return category
    return "Hazardous"


def classify_aqi(
    pm2_5: float | None,
    pm10: float | None,
    us_aqi: float | None = None,
) -> AqiCategory:
    """Classify air quality, preferring Open-Meteo's U.S. AQI when available.

    Concentration-only fallback uses the EPA particulate-matter breakpoints. PM2.5
    is truncated to one decimal place and PM10 to an integer before classification.
    """
    if us_aqi is not None:
        for upper_bound, category in _AQI_CATEGORIES:
            if us_aqi <= upper_bound:
                return category
        return "Hazardous"

    categories: list[AqiCategory] = []
    if pm2_5 is not None:
        truncated_pm25 = math.trunc(pm2_5 * 10.0) / 10.0
        categories.append(_category_from_breakpoints(truncated_pm25, _PM25_BREAKPOINTS))
    if pm10 is not None:
        truncated_pm10 = float(math.trunc(pm10))
        categories.append(_category_from_breakpoints(truncated_pm10, _PM10_BREAKPOINTS))

    if not categories:
        return "Unavailable"
    return max(categories, key=_CATEGORY_RANK.__getitem__)


def _optional_measurement(value: Any) -> float | None:
    """Convert an upstream measurement to a finite float without inventing a zero."""
    if value is None:
        return None
    measurement = float(value)
    return measurement if math.isfinite(measurement) else None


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

    air_quality_guidance = {
        "Good": "air quality is good",
        "Moderate": "air quality is moderate",
        "Unhealthy for Sensitive Groups": (
            "air quality is unhealthy for sensitive groups—reduce prolonged outdoor exertion"
        ),
        "Unhealthy": "air quality is unhealthy—reduce prolonged outdoor exertion",
        "Very Unhealthy": "air quality is very unhealthy—limit outdoor activity",
        "Hazardous": "air quality is hazardous—avoid outdoor activity",
        "Unavailable": "air quality data is unavailable",
    }
    clauses.append(air_quality_guidance[air_quality.category])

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

    pm2_5 = _optional_measurement(current_aq.get("pm2_5"))
    pm10 = _optional_measurement(current_aq.get("pm10"))
    us_aqi = _optional_measurement(current_aq.get("us_aqi"))
    air_quality = AirQualityInsight(
        pm2_5=pm2_5,
        pm10=pm10,
        us_aqi=us_aqi,
        category=classify_aqi(pm2_5, pm10, us_aqi),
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
