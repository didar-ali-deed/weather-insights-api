"""Smoke tests for application construction and dashboard delivery."""

from app.core.config import Settings
from app.main import create_app
from fastapi.testclient import TestClient


def test_health_endpoint_uses_injected_settings() -> None:
    """The health route should report the version passed to create_app."""
    settings = Settings(app_name="Test Weather API", app_version="9.9.9")
    application = create_app(settings)

    with TestClient(application) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "9.9.9"}
    assert application.title == "Test Weather API"


def test_expected_api_routes_are_registered() -> None:
    """Core endpoints should be present in the generated OpenAPI schema."""
    application = create_app(Settings())

    paths = application.openapi()["paths"]

    assert "/health" in paths
    assert "/geocode" in paths
    assert "/weather" in paths
    assert "/insights" in paths


def test_dashboard_is_served_by_the_application() -> None:
    """The dashboard page should be available without a separate frontend server."""
    application = create_app(Settings())

    with TestClient(application) as client:
        response = client.get("/dashboard")

    assert response.status_code == 200
    assert "Weather Insights" in response.text
    assert "searchForm" in response.text
    assert "Temperature trend" in response.text


def test_fastapi_validation_uses_structured_error_response() -> None:
    """Query validation errors should follow the documented error envelope."""
    application = create_app(Settings())

    with TestClient(application) as client:
        response = client.get("/weather?city=Islamabad&days=10")

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "invalid_input",
            "message": "Request validation failed.",
        }
    }


def test_blank_city_uses_structured_semantic_error() -> None:
    """Whitespace-only city names should be rejected after trimming."""
    application = create_app(Settings())

    with TestClient(application) as client:
        response = client.get("/geocode?city=%20%20%20")

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "invalid_input",
            "message": "City query parameter must not be blank.",
        }
    }
