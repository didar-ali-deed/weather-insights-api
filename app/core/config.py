"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings managed via pydantic-settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "weather-insights-api"
    app_version: str = "0.1.0"
    log_level: str = "INFO"

    open_meteo_forecast_url: str = "https://api.open-meteo.com/v1/forecast"
    open_meteo_air_quality_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality"
    open_meteo_geocoding_url: str = "https://geocoding-api.open-meteo.com/v1/search"

    http_timeout_seconds: float = Field(default=5.0, gt=0, le=120)
    http_max_retries: int = Field(default=3, ge=1, le=10)

    cache_ttl_seconds: int = Field(default=600, gt=0)
    cache_maxsize: int = Field(default=256, gt=0)

    rate_limit: str = "60/minute"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
