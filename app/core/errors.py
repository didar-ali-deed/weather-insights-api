"""Custom exceptions and FastAPI exception handlers."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.core.logging import get_logger

logger = get_logger(__name__)


class WeatherInsightsError(Exception):
    """Base application exception mapped to structured HTTP error responses."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code: str = "internal_error"

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class CityNotFoundError(WeatherInsightsError):
    """Raised when geocoding yields no matching city."""

    status_code = status.HTTP_404_NOT_FOUND
    error_code = "city_not_found"

    def __init__(self, city: str) -> None:
        super().__init__(f"City not found: {city}")


class UpstreamServiceError(WeatherInsightsError):
    """Raised when an upstream Open-Meteo API fails or returns invalid data."""

    status_code = status.HTTP_502_BAD_GATEWAY
    error_code = "upstream_service_error"


class InvalidInputError(WeatherInsightsError):
    """Raised when request input fails semantic validation."""

    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    error_code = "invalid_input"


def _error_payload(code: str, message: str) -> dict[str, dict[str, str]]:
    return {"error": {"code": code, "message": message}}


async def weather_insights_exception_handler(
    request: Request,
    exc: WeatherInsightsError,
) -> JSONResponse:
    """Return structured JSON for domain exceptions."""
    log_fn = logger.error if exc.status_code >= 500 else logger.warning
    log_fn(
        "Request failed with domain error",
        extra={
            "path": request.url.path,
            "status_code": exc.status_code,
            "error_code": exc.error_code,
            "detail": exc.message,
        },
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(exc.error_code, exc.message),
    )


async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return the same structured error envelope for FastAPI validation failures."""
    logger.warning(
        "Request validation failed",
        extra={
            "path": request.url.path,
            "fields": [
                ".".join(str(part) for part in error.get("loc", ()))
                for error in exc.errors()
            ],
        },
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=_error_payload("invalid_input", "Request validation failed."),
    )


def rate_limit_exceeded_handler(
    request: Request,
    exc: RateLimitExceeded,
) -> JSONResponse:
    """Return 429 JSON response when a client exceeds rate limits."""
    logger.warning(
        "Rate limit exceeded",
        extra={"path": request.url.path, "detail": str(exc.detail)},
    )
    response = JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content=_error_payload(
            "rate_limit_exceeded",
            f"Rate limit exceeded: {exc.detail}",
        ),
    )
    response = request.app.state.limiter._inject_headers(
        response,
        getattr(request.state, "view_rate_limit", None),
    )
    return response


def register_exception_handlers(app: FastAPI) -> None:
    """Attach global exception handlers to the FastAPI application."""
    app.add_exception_handler(WeatherInsightsError, weather_insights_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(
        RequestValidationError,
        request_validation_exception_handler,
    )
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)  # type: ignore[arg-type]
