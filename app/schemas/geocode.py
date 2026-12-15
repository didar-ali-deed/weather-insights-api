"""Geocode endpoint schema."""

from pydantic import BaseModel


class GeocodeResponse(BaseModel):
    """Normalized geocoding result for a city."""

    city: str
    lat: float
    lon: float
    country: str
    timezone: str | None = None
