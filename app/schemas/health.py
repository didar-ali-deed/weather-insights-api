"""Health endpoint schema."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Service health status payload."""

    status: str
    version: str
