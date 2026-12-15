"""Weather endpoint schemas."""

from pydantic import BaseModel, Field


class CurrentWeather(BaseModel):
    """Normalized current weather conditions."""

    temperature_c: float
    apparent_temperature_c: float
    humidity_percent: float
    wind_speed_kmh: float
    precipitation_mm: float
    weather_code: int


class DailyForecast(BaseModel):
    """Normalized single-day weather forecast."""

    date: str
    temp_max_c: float
    temp_min_c: float
    precipitation_probability_max: float = Field(ge=0, le=100)
    precipitation_sum_mm: float = Field(ge=0)
    weather_code: int


class WeatherResponse(BaseModel):
    """Normalized weather forecast response for a city."""

    city: str
    country: str
    lat: float
    lon: float
    timezone: str
    days: int
    current: CurrentWeather
    daily: list[DailyForecast]
