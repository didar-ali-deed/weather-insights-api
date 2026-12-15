"""Weather and air quality insights schemas."""

from typing import Literal

from pydantic import BaseModel, Field

ComfortLevel = Literal["Cold", "Comfortable", "Hot"]
AqiCategory = Literal["Good", "Moderate", "Unhealthy"]
TemperatureTrend = Literal["rising", "falling", "stable"]


class ComfortInsight(BaseModel):
    """Thermal comfort and heat index assessment."""

    temperature_c: float
    humidity_percent: float
    heat_index_c: float
    comfort_level: ComfortLevel


class AirQualityInsight(BaseModel):
    """Air quality classification derived from PM2.5 and PM10."""

    pm2_5: float = Field(ge=0)
    pm10: float = Field(ge=0)
    category: AqiCategory


class RainInsight(BaseModel):
    """Next 24-hour precipitation probability summary."""

    max_probability_percent: float = Field(ge=0, le=100)
    avg_probability_percent: float = Field(ge=0, le=100)
    likely_rain: bool
    summary: str


class TrendInsight(BaseModel):
    """7-day temperature trend computed via linear regression."""

    direction: TemperatureTrend
    slope_c_per_day: float
    days_analyzed: int


class InsightsResponse(BaseModel):
    """Computed weather and air quality insights for a city."""

    city: str
    country: str
    lat: float
    lon: float
    comfort: ComfortInsight
    air_quality: AirQualityInsight
    rain_24h: RainInsight
    temperature_trend_7d: TrendInsight
    recommendation: str
